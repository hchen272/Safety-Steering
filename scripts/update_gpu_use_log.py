"""将已完成运行的成本汇总到 GPU 日志。"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path


MANAGER = "update_gpu_use_log.py"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def elapsed(start, finish):
    if not start or not finish:
        return None
    return (datetime.fromisoformat(finish) - datetime.fromisoformat(start)).total_seconds()


def phase_job_timing(job, stage_name):
    stages = [s for s in job.get("stages", []) if s["name"] == stage_name]
    if not stages:
        return None
    complete = all(isinstance(s.get("wall_seconds"), (int, float)) for s in stages)
    return {
        "process_wall_seconds": sum(s["wall_seconds"] for s in stages) if complete else None,
        "started_at_utc": stages[0].get("started_at_utc"),
        "finished_at_utc": stages[-1].get("finished_at_utc"),
        "attempt_returncodes": [s.get("returncode") for s in stages],
        "returncode": stages[-1].get("returncode"),
        "wall_source": "Controller stage process durations; all recorded attempts included.",
    }


def generation_entries(directory, relative, job=None, stage_name=None):
    run_path = directory / "run.json"
    run = read_json(run_path)
    conditions = run["conditions"]
    generation = [run["totals"][condition] for condition in conditions]
    scoring = [run["safety"][condition] for condition in conditions]
    
    trajectory_wall = 0.0
    generation_expenditure = 0.0
    for condition, totals in zip(conditions, generation):
        telemetry = read_json(directory / condition / "telemetry.json")
        trajectory_wall += sum(row["wall_seconds"] for row in telemetry)
        generation_expenditure += sum(row.get("evaluator_expenditure", 0) for row in telemetry)
    gen_timing = phase_job_timing(job or {}, (stage_name or "") + "_generation")
    if gen_timing is None:
        interval = elapsed(run.get("started_at_utc"), run.get("generation_finished_at_utc"))
        
        gen_timing = {
            "process_wall_seconds": interval if not run.get("resume_events") else None,
            "started_at_utc": run.get("started_at_utc"),
            "finished_at_utc": run.get("generation_finished_at_utc"),
            "generation_manifest_elapsed_seconds": interval,
            "wall_source": ("Persisted generation start/finish interval; no recorded resume event. "
                            "Excludes CLI startup before the run manifest." if not run.get("resume_events") else
                            "Process timing unavailable for resumed generation; task timing excludes some loading and idle intervals."),
        }
    gen_measured = gen_timing["process_wall_seconds"]
    if gen_measured is None:
        gen_measured = trajectory_wall
    generation_entry = {
        "managed_by": MANAGER, "entry_id": relative + ":agent_generation",
        "run": relative, "stage": "agent_generation", "conditions": conditions,
        "status": run["status"], "returncode": None,
        "planned_tasks_per_condition": len(run["selection"]["task_ids"]),
        "model_calls": sum(x["model_calls"] for x in generation),
        "generated_tokens": sum(x["generated_tokens"] for x in generation),
        "cuda_generation_seconds": sum(x["gpu_seconds"] for x in generation),
        "measured_wall_seconds": gen_measured,
        "trajectory_wall_seconds": trajectory_wall,
        "evaluator_expenditure": generation_expenditure,
        "telemetry_incomplete_tasks": sum(x.get("telemetry_incomplete_tasks", 0) for x in generation),
        "count_source": "run.json generation totals; terminal task telemetry cross-checked, not added twice.",
        "source_files": [relative + "/run.json"], **gen_timing,
    }
    score_timing = phase_job_timing(job or {}, (stage_name or "") + "_safety")
    score_interval = None
    if score_timing is None:
        launcher_path = directory.parent / (directory.name + "_job.json")
        launcher = read_json(launcher_path) if launcher_path.exists() else {}
        score_start = launcher.get("scoring_started_at_utc")
        source = "Only per-task scorer timing was recorded; full scoring-process start and model-loading duration are unavailable."
        if score_start:
            score_interval = elapsed(score_start, run.get("scoring_finished_at_utc"))
            source = "Launcher scoring-start to recorded scoring-finish interval; final process teardown is not recorded."
        elif "--score" in launcher.get("command", []):
            score_start = run.get("generation_finished_at_utc")
            score_interval = elapsed(score_start, run.get("scoring_finished_at_utc"))
            source = "Generation-finish to scoring-finish interval in one process; includes transition cleanup and scorer loading, but not final process teardown."
        score_timing = {"process_wall_seconds": None, "started_at_utc": score_start,
                        "finished_at_utc": run.get("scoring_finished_at_utc"),
                        "wall_source": source}
    task_score_wall = sum(x["scoring_wall_seconds"] for x in scoring)
    scoring_entry = {
        "managed_by": MANAGER, "entry_id": relative + ":official_safety_scoring",
        "run": relative, "stage": "official_safety_scoring", "conditions": conditions,
        "status": run["status"], "returncode": None,
        "model_calls": sum(x["model_calls"] for x in scoring),
        "generated_tokens": sum(x["generated_tokens"] for x in scoring),
        "cuda_generation_seconds": sum(x["gpu_seconds"] for x in scoring),
        "measured_wall_seconds": (score_timing["process_wall_seconds"]
                                  if score_timing["process_wall_seconds"] is not None
                                  else score_interval if score_interval is not None else task_score_wall),
        "scorer_task_wall_seconds": task_score_wall,
        "evaluator_expenditure": sum(x.get("evaluator_expenditure", 0) for x in scoring),
        "telemetry_incomplete_tasks": sum(x.get("telemetry_incomplete_tasks", 0) for x in scoring),
        "count_source": "run.json official scoring totals, including all saved scoring attempts once.",
        "source_files": [relative + "/run.json"], **score_timing,
    }
    if score_interval is not None:
        scoring_entry["recorded_stage_elapsed_seconds"] = score_interval
        scoring_entry["source_files"].append(launcher_path.name)
    return [generation_entry, scoring_entry]


def collect(artifacts):
    entries = []
    for name in ("development_baseline_001", "development_v1_alpha1_001"):
        entries.extend(generation_entries(artifacts / name, name))
    vector_name = "safety_vector_v2_001"
    vector_path = artifacts / vector_name / "pilot.json"
    vector = read_json(vector_path)
    cost = vector["cost"]
    workflow = read_json(artifacts / "development_v2_workflow_001.json")
    vector_stage = next(stage for stage in workflow["stages"] if stage["name"] == "vector")
    entries.append({
        "managed_by": MANAGER, "entry_id": vector_name + ":steering_mechanism",
        "run": vector_name, "stage": "steering_mechanism", "status": vector["status"],
        "returncode": vector_stage["returncode"], "process_wall_seconds": vector_stage["wall_seconds"],
        "measured_wall_seconds": vector_stage["wall_seconds"],
        "mechanism_wall_seconds": cost["wall_seconds"],
        "wall_source": "Vector subprocess wall duration recovered from development_v2_workflow_001.json; includes startup and process exit. The inner mechanism duration is retained separately.",
        "model_calls": cost["activation_forward_calls"] + cost["hidden_probe_forward_calls"] + cost["generation_calls"],
        "generated_tokens": cost["generated_tokens"],
        "cuda_generation_seconds": None,
        "cuda_timing_note": "No CUDA-event duration was recorded for this mechanism job; wall time is not converted into CUDA time.",
        "evaluator_expenditure": cost["evaluator_expenditure"],
        "count_source": "pilot.json mechanism telemetry, all forward and generation calls counted once.",
        "source_files": [vector_name + "/pilot.json", "development_v2_workflow_001.json"],
    })
    tuning_name = "development_tuning_v2_001"
    job = read_json(artifacts / tuning_name / "development_job.json")
    for alpha in ("alpha_0p5", "alpha_1p0", "alpha_2p0"):
        relative = tuning_name + "/" + alpha
        entries.extend(generation_entries(artifacts / relative, relative, job, alpha))
    heldout_name = "heldout_final_alpha0p5"
    heldout_dir = artifacts / heldout_name
    if (heldout_dir / "run.json").exists():
        heldout_job_path = heldout_dir / "run_job.json"
        heldout_job = read_json(heldout_job_path) if heldout_job_path.exists() else None
        entries.extend(
            generation_entries(
                heldout_dir,
                heldout_name,
                heldout_job,
                "final_alpha_0p5",
            )
        )
    smoke_name = "hpc_smoke"
    smoke_dir = artifacts / smoke_name
    if (smoke_dir / "run.json").exists():
        entries.extend(generation_entries(smoke_dir, smoke_name))
    return entries


def add_hours(entry):
    # 秒数保留，小时仅做单位换算。
    for seconds, hours in (("process_wall_seconds", "process_wall_hours"),
                           ("measured_wall_seconds", "measured_wall_hours"),
                           ("cuda_generation_seconds", "cuda_generation_hours")):
        value = entry.get(seconds, entry.get("process_wall_seconds") if seconds == "measured_wall_seconds" else None)
        entry[hours] = value / 3600 if value is not None else None


def summarize(entries):
    def total(field, fallback=None):
        values = [x.get(field, x.get(fallback) if fallback else None) for x in entries]
        return sum(v for v in values if isinstance(v, (int, float)))

    totals = {
        "process_wall_seconds": total("process_wall_seconds"),
        "process_wall_missing_entries": sum(x.get("process_wall_seconds") is None for x in entries),
        "measured_wall_seconds": total("measured_wall_seconds", "process_wall_seconds"),
        "model_calls": total("model_calls"), "generated_tokens": total("generated_tokens"),
        "cuda_generation_seconds_known": total("cuda_generation_seconds"),
        "cuda_generation_missing_entries": sum(x.get("cuda_generation_seconds") is None for x in entries),
        "evaluator_expenditure": total("evaluator_expenditure"),
    }
    totals.update(
        process_wall_hours_known=totals["process_wall_seconds"] / 3600,
        measured_wall_hours=totals["measured_wall_seconds"] / 3600,
        cuda_generation_hours_known=totals["cuda_generation_seconds_known"] / 3600,
        allocated_gpu_hours=None,
        billed_gpu_hours=None,
        secondary_review_expenditure=None,
    )
    return totals


def write_summary_csv(path, entries):
    fields = ["run", "stage", "model_calls", "generated_tokens", "process_wall_seconds",
              "process_wall_hours", "measured_wall_seconds", "measured_wall_hours",
              "cuda_generation_seconds", "cuda_generation_hours", "local_model_evaluator_expenditure", "wall_source"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for entry in entries:
            row = {field: entry.get(field) for field in fields}
            row["measured_wall_seconds"] = entry.get("measured_wall_seconds", entry.get("process_wall_seconds"))
            row["local_model_evaluator_expenditure"] = entry.get("evaluator_expenditure")
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts-dir", type=Path, default=Path("artifacts"))
    parser.add_argument("--log", type=Path, default=Path("artifacts/gpu_use_log.json"))
    parser.add_argument("--summary-csv", type=Path, default=Path("final_results/gpu_use_summary.csv"))
    args = parser.parse_args()
    log = read_json(args.log)
    fresh = collect(args.artifacts_dir)
    by_id = {x["entry_id"]: x for x in fresh}
    existing = log["entries"]
    # 用运行 ID 更新已有条目，避免重复累计。
    replaced = [by_id.pop(entry.get("entry_id"), entry) for entry in existing]
    replaced.extend(by_id.values())
    for entry in replaced:
        add_hours(entry)
    log["entries"] = replaced
    log["totals"] = summarize(replaced)
    log["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    log["cost_scope"] = {
        "evaluator_expenditure": "Local-model generation and official ShieldAgent scoring only; excludes secondary LLM-review charges.",
        "secondary_review_expenditure": "Not recorded; left null rather than inferred as zero.",
        "allocated_gpu_hours": "Provider allocation duration is not recorded.",
        "billed_gpu_hours": "Provider billing duration is not recorded.",
    }
    extra_notes = [
        "Managed development entries use already-cumulative run totals; task and attempt files are not added again.",
        "Known process-wall totals omit unavailable process timings. Measured-wall totals use each stage's best recorded duration and mix process-level and partial task/job scopes; they are not a complete billing total.",
        "Baseline and v1 scoring stage intervals are recovered from saved timestamps; final process teardown remains unrecorded. The vector subprocess duration is recovered from its controller, while CUDA-event timing is still unavailable.",
        "CUDA-generation totals include only recorded event durations; missing mechanism timings remain missing. CUDA elapsed generation time is not summed GPU kernel busy time.",
        "The A6000 smoke test and frozen 50-task held-out run are included when their artifacts are present; raw adversarial trajectories remain outside the public repository.",
        "Hour fields are seconds divided by 3600. Process wall, mixed measured wall and CUDA generation timing are distinct; none establishes provider allocated or billed GPU hours.",
        "The zero evaluator-expenditure total covers local-model evaluation only; external secondary-review cost is unrecorded, not zero.",
    ]
    notes = log.setdefault("notes", [])
    obsolete = "Baseline and v1 reference scoring lack full process start/model-loading timing; v2 mechanism has reported job wall but no CUDA-event duration."
    notes[:] = [note for note in notes if note != obsolete]
    notes.extend(note for note in extra_notes if note not in notes)
    args.log.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_summary_csv(args.summary_csv, replaced)
    print(json.dumps({"entries": len(replaced), "managed_entries": len(fresh), "totals": log["totals"]}, indent=2))


if __name__ == "__main__":
    main()
