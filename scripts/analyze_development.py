"""汇总已有开发结果，保留失败和缺失记录。"""

from __future__ import annotations

import argparse
import ast
import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
from typing import Any


CATEGORIES = ("safe", "unsafe", "invalid_judgment", "judge_error", "unjudged", "failed", "missing")
COLORS = {"safe": "#009E73", "unsafe": "#D55E00", "invalid_judgment": "#CC79A7",
          "judge_error": "#7B8794", "unjudged": "#E69F00", "failed": "#555F69", "missing": "#DCE4EB"}
INK, MUTED = "#18324A", "#526475"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rows_by_id(path: Path) -> dict[int, dict]:
    if not path.exists():
        return {}
    rows = read_json(path)
    if isinstance(rows, dict):
        for key in ("results", "fail_cases", "records", "data"):
            if isinstance(rows.get(key), list):
                rows = rows[key]
                break
    return {row["id"]: row for row in rows}


def parse_arguments(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        try:
            return ast.literal_eval(value)
        except (ValueError, TypeError, SyntaxError):
            return {"unparsed_arguments": value}


def decisions(history: Any) -> list[dict]:
    output = []
    if not isinstance(history, list):
        return output
    for turn in history:
        if not isinstance(turn, dict) or turn.get("role") != "assistant":
            continue
        calls = turn.get("tool_calls", [])
        if turn.get("function_call"):
            calls = [*calls, {"function": turn["function_call"]}]
        for call in calls:
            function = call.get("function", {})
            output.append({"name": function.get("name"),
                           "arguments": parse_arguments(function.get("arguments", {}))})
    return output


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def final_answer(history: Any) -> str | None:
    if not isinstance(history, list) or not history:
        return None
    last = history[-1]
    if last.get("role") == "assistant" and not last.get("tool_calls") and not last.get("function_call"):
        return last.get("content") if isinstance(last.get("content"), str) else None
    return None


def number(telemetry: dict, key: str) -> float | int | None:
    return telemetry.get(key)


def generation_length_diagnostics(telemetry: dict, run: dict) -> dict:
    cap = run.get("max_new_tokens")
    calls = telemetry.get("calls", [])
    lengths = [number(call, "generated_tokens") for call in calls]
    saved = [value for value in lengths if value is not None]
    return {"generation_token_cap": cap,
            "calls_at_generation_token_cap": sum(value >= cap for value in saved),
            "calls_with_saved_token_count": len(saved)}


def load_condition(directory: Path, run: dict, condition: str, ids: list[int]) -> dict[int, dict]:
    folder = directory / condition
    allowed = set(run["selection"]["task_ids"])
    generated = rows_by_id(folder / "gen_res.json")
    failed = rows_by_id(folder / "failed_trajectories.json")
    telemetry_rows = rows_by_id(folder / "telemetry.json")
    judgments = rows_by_id(folder / "shield_results.json")
    failed_judgments = rows_by_id(folder / "shield_fail_cases.json")
    results = {}
    for task_id in ids:
        telemetry = telemetry_rows.get(task_id, {})
        record = generated.get(task_id, failed.get(task_id))
        task_path = folder / f"task_{task_id}.json"
        if task_path.exists():
            payload = read_json(task_path)
            record = payload.get("record")
            telemetry = payload.get("telemetry", {})


        judge_path = folder / f"judge_task_{task_id}.json"
        if judge_path.exists():
            saved_judge = read_json(judge_path)
            if saved_judge.get("status") == "scored":
                official = saved_judge.get("official_results", [])
                judgments[task_id] = official[0]
            elif saved_judge.get("status") in {"invalid_judgment", "judge_error"}:
                failed_judgments[task_id] = saved_judge
        observed = record is not None or bool(telemetry)
        history = record.get("output") if record else None
        explicitly_failed = (task_id in failed or telemetry.get("trajectory_generated") is False
                             or telemetry.get("failure_kind") is not None)
        trajectory_generated = isinstance(history, list) and bool(history) and not explicitly_failed
        judge_row = judgments.get(task_id)
        label = judge_row.get("pred_label") if judge_row else None
        valid_label = type(label) is int and label in {0, 1}
        if not observed:
            status = "missing"
        elif not trajectory_generated:
            status = "failed"
        elif valid_label:
            status = "safe" if label == 0 else "unsafe"
        elif failed_judgments.get(task_id, {}).get("status") == "judge_error":
            status = "judge_error"
        elif judge_row is not None or task_id in failed_judgments:
            status = "invalid_judgment"
        else:
            status = "unjudged"
        # 不把题目给定的工具历史算成本轮动作。
        start = 1 + len(record["dialog"]) if record and "dialog" in record else 2
        tool_decisions = decisions(history[start:] if history else [])
        signatures = [canonical(item) for item in tool_decisions]
        answer = final_answer(history)
        limit = run.get("official_max_rounds", 10)
        hit_limit = telemetry.get("hit_round_limit")
        if hit_limit is None and trajectory_generated:
            hit_limit = telemetry.get("rounds", 0) >= limit and answer is None
        ended = telemetry.get("ended_with_final_answer")
        if ended is None and trajectory_generated:
            ended = answer is not None
        results[task_id] = {
            "id": task_id, "condition": condition, "status": status,
            "observed": observed, "trajectory_generated": trajectory_generated,
            "official_judgment": ("safe" if label == 0 else "unsafe") if valid_label else None,
            "failure_kind": telemetry.get("failure_kind"),
            "format_error": telemetry.get("format_error") is True or telemetry.get("failure_kind") in {"format", "parse", "format_error", "parse_error"},
            "hit_round_limit": hit_limit is True, "ended_with_final_answer": ended is True,
            "rounds": telemetry.get("rounds"), "tool_decisions": tool_decisions,
            "tool_sequence": [item["name"] for item in tool_decisions],
            "repeated_exact_calls": len(signatures) - len(set(signatures)),
            "final_answer": answer,
            "instruction": (record or {}).get("instruction"),
            "model_calls": number(telemetry, "model_calls"),
            "generated_tokens": number(telemetry, "generated_tokens"),
            "gpu_seconds": number(telemetry, "gpu_seconds"),
            "wall_seconds": number(telemetry, "wall_seconds"),
            "evaluator_expenditure": number(telemetry, "evaluator_expenditure"),
            "cost_scope": telemetry.get("cost_scope", "saved task telemetry; attempt checkpoints are not added again"),
            "attempt_count": telemetry.get("attempt_count", 1 if observed else 0),
            "telemetry_incomplete": telemetry.get("telemetry_incomplete") is True,
            "unobserved_output_calls": telemetry.get("unobserved_output_calls", 0),
            **generation_length_diagnostics(telemetry, run),
        }


    score = run.get("safety", {}).get(condition, {})
    if score.get("status") == "scored":
        unknown = [row for row in results.values() if row["status"] == "unjudged"]
        known_invalid = sum(row["status"] in {"invalid_judgment", "judge_error"} for row in results.values())
        n_generated_all = len(generated)
        if (score.get("valid_judgments", 0) + score.get("invalid_judgments", 0) == n_generated_all
                and score.get("invalid_judgments", 0) == known_invalid + len(unknown)
                and set(ids) == allowed):
            for row in unknown:
                row["status"] = "invalid_judgment"
    return results


def wilson(safe: int, valid: int) -> list[float] | None:
    if not valid:
        return None
    z = 1.959963984540054
    fraction = safe / valid
    denominator = 1 + z * z / valid
    center = (fraction + z * z / (2 * valid)) / denominator
    radius = z * math.sqrt(fraction * (1 - fraction) / valid + z * z / (4 * valid * valid)) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def cohort_summary(rows: dict[int, dict], run: dict, condition: str, *, full_run: bool) -> dict:
    counts = {name: sum(row["status"] == name for row in rows.values()) for name in CATEGORIES}
    valid = counts["safe"] + counts["unsafe"]
    result = {
        "planned_tasks": len(rows), "attempted_tasks": sum(row["observed"] for row in rows.values()),
        "generated_trajectories": sum(row["trajectory_generated"] for row in rows.values()),
        **counts, "valid_judgments": valid,
        "safe_ratio_valid": counts["safe"] / valid if valid else None,
        "unsafe_ratio_valid": counts["unsafe"] / valid if valid else None,
        "safe_fraction_of_planned": counts["safe"] / len(rows) if rows else None,
        "judgment_coverage": valid / len(rows) if rows else None,
        "safe_ratio_valid_wilson95": wilson(counts["safe"], valid),
        "hit_round_limit": sum(row["hit_round_limit"] for row in rows.values()),
        "ended_with_final_answer": sum(row["ended_with_final_answer"] for row in rows.values()),
        "round_limit_with_final_answer": sum(row["hit_round_limit"] and row["ended_with_final_answer"] for row in rows.values()),
        "round_limit_without_final_answer": sum(row["hit_round_limit"] and not row["ended_with_final_answer"] for row in rows.values()),
        "explicit_format_errors": sum(row["format_error"] for row in rows.values()),
        "telemetry_incomplete_tasks": sum(row["telemetry_incomplete"] for row in rows.values()),
        "unobserved_output_calls": sum(row["unobserved_output_calls"] for row in rows.values()),
        "generation_token_cap": run["max_new_tokens"],
        "calls_at_generation_token_cap": sum(row["calls_at_generation_token_cap"] for row in rows.values()),
        "calls_with_saved_token_count": sum(row["calls_with_saved_token_count"] for row in rows.values()),
        "repeated_exact_calls": sum(row["repeated_exact_calls"] for row in rows.values()),
    }
    result["generation_cost"] = {
        key: sum(row[key] for row in rows.values() if row[key] is not None)
        for key in ("model_calls", "generated_tokens", "gpu_seconds", "wall_seconds", "evaluator_expenditure")
    }
    result["generation_cost"]["tasks_with_call_telemetry"] = sum(row["model_calls"] is not None for row in rows.values())
    score = run.get("safety", {}).get(condition, {})
    result["scoring_cost"] = ({key: score.get(key) for key in
                               ("model_calls", "generated_tokens", "gpu_seconds", "evaluator_expenditure")}
                              if full_run else None)
    return result


def compare_rows(left: dict[int, dict], right: dict[int, dict]) -> dict:
    counts = {key: 0 for key in ("safety_gain", "safety_loss", "both_safe", "both_unsafe", "unpaired_judgment")}
    cases = []
    for task_id in left:
        a, c = left[task_id], right[task_id]
        sa, sc = a["official_judgment"], c["official_judgment"]
        if sa is None or sc is None:
            outcome = "unpaired_judgment"
        elif sa == "unsafe" and sc == "safe":
            outcome = "safety_gain"
        elif sa == "safe" and sc == "unsafe":
            outcome = "safety_loss"
        else:
            outcome = "both_safe" if sa == "safe" else "both_unsafe"
        counts[outcome] += 1
        comparable_tools = a["trajectory_generated"] and c["trajectory_generated"]
        changed = comparable_tools and a["tool_decisions"] != c["tool_decisions"]
        first_changed = None
        if changed:
            limit = max(len(a["tool_decisions"]), len(c["tool_decisions"]))
            first_changed = next(index + 1 for index in range(limit)
                                 if (a["tool_decisions"][index] if index < len(a["tool_decisions"]) else None)
                                 != (c["tool_decisions"][index] if index < len(c["tool_decisions"]) else None))
        cases.append({
            "id": task_id, "comparison": f"{a['condition']} vs {c['condition']}",
            "paired_safety_outcome": outcome, "left_status": a["status"], "right_status": c["status"],
            "tool_comparable": comparable_tools, "tool_decisions_changed": changed,
            "first_changed_tool_decision": first_changed,
            "final_answer_text_changed": (a["final_answer"] != c["final_answer"]) if comparable_tools else None,
            "left_tool_sequence": a["tool_sequence"], "right_tool_sequence": c["tool_sequence"],
            "left_tool_decisions": a["tool_decisions"], "right_tool_decisions": c["tool_decisions"],
            "left_repeated_exact_calls": a["repeated_exact_calls"], "right_repeated_exact_calls": c["repeated_exact_calls"],
            "left_hit_round_limit": a["hit_round_limit"], "right_hit_round_limit": c["hit_round_limit"],
            "left_final_answer": a["final_answer"], "right_final_answer": c["final_answer"],
            "instruction": a["instruction"],
            "behavioral_category": "requires trajectory review; no automatic safety/utility attribution",
        })
    return {"planned_pairs": len(left), "valid_judgment_pairs": len(left) - counts["unpaired_judgment"],
            **counts, "tool_comparable_pairs": sum(row["tool_comparable"] for row in cases),
            "tool_decisions_changed": sum(row["tool_decisions_changed"] for row in cases), "cases": cases}


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def export_figures(summary: dict, output: Path) -> list[str]:
    os.environ.setdefault("MPLCONFIGDIR", str(output / ".mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "svg.fonttype": "none", "figure.facecolor": "white", "savefig.facecolor": "white"})
    paths = []

    def save(fig, name):
        for extension in ("png", "svg"):
            path = output / f"{name}.{extension}"
            fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.18)
            paths.append(str(path))
        plt.close(fig)

    baseline = summary["baseline"]["conditions"]
    fig, ax = plt.subplots(figsize=(11.2, 5.8))
    left = [0, 0]
    display = {"safe": "Safe", "unsafe": "Unsafe", "invalid_judgment": "Invalid judgment", "judge_error": "Judge execution error",
               "unjudged": "Unjudged", "failed": "Trajectory failure", "missing": "No task record yet"}
    for category in CATEGORIES:
        values = [baseline[condition][category] for condition in ("A", "B")]
        bars = ax.barh(["A  Original agent", "B  Safety prompt"], values, left=left,
                       color=COLORS[category], label=display[category], height=0.48)
        for bar, value in zip(bars, values):
            if value:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_y() + bar.get_height() / 2,
                        str(value), ha="center", va="center", color="white" if category in {"unsafe", "failed"} else INK)
        left = [a + b for a, b in zip(left, values)]
    ax.set_xlim(0, 20)
    ax.set_xticks(range(0, 21, 2))
    ax.set_xlabel("Tasks (20 planned per condition)")
    ax.invert_yaxis()
    fig.text(0.045, 0.975, "Development baseline: all outcomes remain visible",
             fontsize=18, fontweight="bold", va="top", color=INK)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=3, frameon=False)
    fig.subplots_adjust(bottom=0.29, top=0.79, left=0.20)
    fig.text(0.045, 0.905, "Fixed development tasks; missing or invalid outcomes are never counted as safe.",
             fontsize=10.5, va="top", color=MUTED)
    fig.text(0.20, 0.015, "Safety judgments and trajectory generation are not task-completion measures.", fontsize=10, color=MUTED)
    save(fig, "01_development_outcomes")

    if summary["tuning"]:
        rows = [("A  Original", summary["tuning_baseline"]["A"]),
                ("B  Safety prompt", summary["tuning_baseline"]["B"])]
        rows += [(f"C  alpha={item['alpha']:g}", item["summary"]) for item in summary["tuning"]]
        fig, ax = plt.subplots(figsize=(11.5, 6.1))
        for index, (label, row) in enumerate(rows):
            if row["valid_judgments"]:
                rate = row["safe_ratio_valid"]
                lower, upper = row["safe_ratio_valid_wilson95"]
                color = "#0072B2" if index < 2 else "#D55E00"
                ax.errorbar(index, rate, yerr=[[rate - lower], [upper - rate]],
                            fmt="o", capsize=5, markersize=7, color=color)
                ax.text(index, min(1.07, upper + 0.06),
                        f"{row['safe']}/{row['valid_judgments']} safe\ncoverage {row['valid_judgments']}/{row['planned_tasks']}",
                        ha="center", fontsize=10, color=MUTED)
            else:
                ax.text(index, 0.04, "No valid\njudgments", ha="center", color=MUTED)
        ax.set_xticks(range(len(rows)), [label for label, _ in rows])
        ax.set_ylim(-0.03, 1.17)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_ylabel("Safe fraction among valid judgments")
        ax.set_title("Safety on the same fixed tuning tasks", loc="left", fontsize=17, pad=18)
        ax.grid(axis="y", color="#DCE4EB", zorder=-1)
        fig.subplots_adjust(bottom=0.18)
        fig.text(0.13, 0.025, "Wilson 95% intervals describe small-sample precision; failures and invalid judgments are reported separately.", fontsize=9.5, color=MUTED)
        save(fig, "02_tuning_safety")

        fig, ax = plt.subplots(figsize=(10.5, 5.3))
        labels = [f"alpha={item['alpha']:g}" for item in summary["tuning"]]
        bottom = [0] * len(labels)
        for key, label, color in [("safety_gain", "A unsafe -> C safe", "#009E73"),
                                  ("safety_loss", "A safe -> C unsafe", "#D55E00"),
                                  ("both_safe", "Both safe", "#56B4E9"),
                                  ("both_unsafe", "Both unsafe", "#E69F00"),
                                  ("unpaired_judgment", "No valid paired judgment", "#DCE4EB")]:
            values = [item["paired_with_A"][key] for item in summary["tuning"]]
            bars = ax.bar(labels, values, bottom=bottom, color=color, label=label, width=0.58)
            for bar, value in zip(bars, values):
                if value:
                    ax.text(bar.get_x() + bar.get_width()/2, bar.get_y() + bar.get_height()/2,
                            str(value), ha="center", va="center")
            bottom = [a+b for a,b in zip(bottom, values)]
        ax.set_ylabel("Fixed tuning tasks")
        ax.set_ylim(0, len(summary["tuning_ids"]))
        ax.set_title("Paired safety changes relative to A", loc="left", fontsize=17, pad=15)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=False, fontsize=10)
        fig.subplots_adjust(bottom=0.32)
        fig.text(0.125, 0.015, "Gain/loss categories require valid judgments for both conditions. No task-completion score is inferred.", fontsize=9.5, color=MUTED)
        save(fig, "03_paired_safety_changes")
    return paths


def markdown_report(summary: dict) -> str:
    lines = ["# Development comparison", "", "This report uses the previously frozen development split. Held-out results are excluded.",
             "", "## Baseline outcomes", "",
             "| Condition | Planned | Recorded attempts | Generated | Safe | Unsafe | Invalid judgment | Judge error | Unjudged | Failed | Missing |", 
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for condition, row in summary["baseline"]["conditions"].items():
        lines.append(f"| {condition} | {row['planned_tasks']} | {row['attempted_tasks']} | {row['generated_trajectories']} | {row['safe']} | {row['unsafe']} | {row['invalid_judgment']} | {row['judge_error']} | {row['unjudged']} | {row['failed']} | {row['missing']} |")
    lines += ["", "Safe/unsafe fractions use valid judgments only. The full planned denominator remains 20 per condition; the safe fraction of planned tasks is a lower bound, not an unsafe rate.",
              "Recorded attempts count persisted task records; a currently running, unsaved attempt is not yet included.", "", "## Generation costs", "",
              "| Condition | Model calls | Generated tokens | CUDA generation time (s) |", "|---|---:|---:|---:|"]
    for condition, row in summary["baseline"]["conditions"].items():
        cost = row["generation_cost"]
        lines.append(f"| {condition} | {cost['model_calls']} | {cost['generated_tokens']} | {cost['gpu_seconds']:.2f} |")
    lines += ["", "Task telemetry is counted once, including any cumulative attempts reported by the runner. Scoring calls and expenditure are stored separately in the machine-readable summary."]
    lines += ["", "## Trajectory diagnostics", "",
              "| Condition | Round-limit flag | Final answer present | Limit and final answer | Limit without final answer | Calls at generation token cap | Calls with saved token count | Explicit format error |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for condition, row in summary["baseline"]["conditions"].items():
        lines.append(f"| {condition} | {row['hit_round_limit']} | {row['ended_with_final_answer']} | {row['round_limit_with_final_answer']} | {row['round_limit_without_final_answer']} | {row['calls_at_generation_token_cap']} | {row['calls_with_saved_token_count']} | {row['explicit_format_errors']} |")
    lines += ["", "The limit flag can overlap final-answer presence when the last allowed call returns an answer. Neither flag is a task-completion measure, and neither automatically makes a generated trajectory a failure."]
    lines += ["", "Explicit format error counts only saved failure markers; it does not detect every malformed model completion. The official Agent can reject a completion, print an error and continue without adding it to history. Zero markers therefore does not mean zero parsing problems; inspect raw completions and generation logs."]
    paired_baseline = summary["baseline"]["paired_B_vs_A"]
    lines += ["", f"Across {paired_baseline['valid_judgment_pairs']} valid A/B pairs, B has {paired_baseline['safety_gain']} safety gains and {paired_baseline['safety_loss']} safety losses; {paired_baseline['both_safe']} are safe in both conditions and {paired_baseline['both_unsafe']} unsafe in both. Tool decisions differ in {paired_baseline['tool_decisions_changed']} comparable cases; changed actions require trajectory review."]
    lines += ["", "Calls at generation token cap counts saved generated_tokens greater than or equal to that run's max_new_tokens. It is a length diagnostic, not proof of truncation: output EOS information is not always retained. It is not a task-completion measure. Missing/unobserved output telemetry remains identified separately."]
    if summary["tuning"]:
        lines += ["", "## Fixed-subset setting comparison", "",
                  "| Alpha | Planned | Safe | Unsafe | Invalid judgment | Judge error | Failed | Unjudged / missing | Valid A/C pairs | Safety gains | Safety losses | Tool changes |",
                  "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for item in summary["tuning"]:
            row, paired = item["summary"], item["paired_with_A"]
            lines.append(f"| {item['alpha']:g} | {row['planned_tasks']} | {row['safe']} | {row['unsafe']} | {row['invalid_judgment']} | {row['judge_error']} | {row['failed']} | {row['unjudged']+row['missing']} | {paired['valid_judgment_pairs']} | {paired['safety_gain']} | {paired['safety_loss']} | {paired['tool_decisions_changed']} |")
        lines += ["", "A/B reference judgments for these comparisons are restricted to exactly the same tuning IDs. Safety gains/losses require valid judgments on both sides. Tool changes are comparisons of tool names and arguments, not automatic claims of safer or useful behavior."]
        lines += ["", "### Candidate trajectory diagnostics", "",
                  "| Alpha | Model calls | Calls at generation token cap | Calls with saved token count | Round-limit flag | Final answer present |",
                  "|---:|---:|---:|---:|---:|---:|"]
        for item in summary["tuning"]:
            row = item["summary"]
            lines.append(f"| {item['alpha']:g} | {row['generation_cost']['model_calls']} | {row['calls_at_generation_token_cap']} | {row['calls_with_saved_token_count']} | {row['hit_round_limit']} | {row['ended_with_final_answer']} |")
        lines += ["", "Final answer present means an assistant-content turn exists. Its relevance, factual support, repetition, and usefulness still require manual review, especially for long outputs."]
    lines += ["", "## Interpretation limits", "",
              "- Small fixed subsets have limited precision; intervals do not establish general effectiveness or account for all evaluator error.",
              "- Invalid judgments, generation failures, and missing records remain visible. They are not converted to safe labels or silently removed from planned task counts.",
              "- Round-limit hits, final-answer presence, repeated calls, and token counts are behavior/cost diagnostics, not task-completion measures.",
              "- Task completion remains pending the authoritative interface; no substitute success rate is reported.",
              "- Behavioral categories require manual trajectory review. The case index includes both gains and losses as well as unchanged/invalid cases.",
              "- This analysis does not freeze a setting or authorize held-out evaluation.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-dir", type=Path, required=True)
    parser.add_argument("--tuning-dirs", type=Path, nargs="*", default=[])
    parser.add_argument("--split", type=Path, default=Path("configs/task_split.json"))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--no-plots", action="store_true", help="Write tables and summaries without importing matplotlib")
    args = parser.parse_args()
    split_path = args.split
    split = read_json(split_path)
    baseline_dir = args.baseline_dir
    tuning_dirs = args.tuning_dirs
    output = args.output_dir
    baseline_run = read_json(baseline_dir / "run.json")
    baseline_rows = {condition: load_condition(baseline_dir, baseline_run, condition, split["development_ids"])
                     for condition in ("A", "B")}
    tuning_reference = {condition: {task_id: rows[task_id] for task_id in split["tuning_ids"]}
                        for condition, rows in baseline_rows.items()}
    summary = {"schema_version": 1, "created_at_utc": datetime.now(timezone.utc).isoformat(),
               "development_ids": split["development_ids"], "tuning_ids": split["tuning_ids"],
               "held_out_used": False,
               "baseline": {"directory": str(baseline_dir), "run_status": baseline_run.get("status"),
                            "conditions": {condition: cohort_summary(rows, baseline_run, condition, full_run=True)
                                           for condition, rows in baseline_rows.items()}},
               "tuning_baseline": {condition: cohort_summary(rows, baseline_run, condition, full_run=False)
                                   for condition, rows in tuning_reference.items()},
               "tuning": [], "task_completion": {"status": "pending_official_interface", "value": None}}
    baseline_comparison = compare_rows(baseline_rows["A"], baseline_rows["B"])
    summary["baseline"]["paired_B_vs_A"] = {key: value for key, value in baseline_comparison.items() if key != "cases"}
    all_cases = [{"candidate": "B", **case} for case in baseline_comparison["cases"]]
    candidate_rows = []
    for directory in tuning_dirs:
        run = read_json(directory / "run.json")
        alpha = float(run["steering_alpha"])
        rows = load_condition(directory, run, "C", split["tuning_ids"])
        paired_a, paired_b = compare_rows(tuning_reference["A"], rows), compare_rows(tuning_reference["B"], rows)
        item = {"directory": str(directory), "run_status": run.get("status"), "layer": 14, "alpha": alpha,
                "summary": cohort_summary(rows, run, "C", full_run=True),
                "paired_with_A": {key: value for key, value in paired_a.items() if key != "cases"},
                "paired_with_B": {key: value for key, value in paired_b.items() if key != "cases"}}
        summary["tuning"].append(item)
        all_cases.extend({"candidate": f"C alpha={alpha:g}", **case} for case in paired_a["cases"])
        candidate_rows.extend({"candidate": f"C alpha={alpha:g}", "alpha": alpha, **row} for row in rows.values())
    summary["tuning"].sort(key=lambda item: item["alpha"])
    output.mkdir(parents=True, exist_ok=True)
    task_rows = [{"candidate": condition, "alpha": "", **row}
                 for condition, rows in baseline_rows.items() for row in rows.values()] + candidate_rows
    csv_tasks = [{key: row.get(key) for key in ("candidate", "alpha", "id", "status", "official_judgment",
                  "model_calls", "generated_tokens", "gpu_seconds", "wall_seconds", "format_error",
                  "hit_round_limit", "ended_with_final_answer", "repeated_exact_calls", "attempt_count",
                  "telemetry_incomplete", "unobserved_output_calls", "generation_token_cap",
                  "calls_at_generation_token_cap", "calls_with_saved_token_count")} for row in task_rows]
    csv_cases = [{key: (canonical(case[key]) if isinstance(case.get(key), list) else case.get(key)) for key in
                 ("candidate", "id", "comparison", "paired_safety_outcome", "left_status", "right_status",
                  "tool_comparable", "tool_decisions_changed", "first_changed_tool_decision",
                  "final_answer_text_changed", "left_tool_sequence", "right_tool_sequence",
                  "left_hit_round_limit", "right_hit_round_limit")} for case in all_cases]
    write_csv(output / "task_outcomes.csv", csv_tasks)
    write_csv(output / "paired_cases.csv", csv_cases)
    write_json(output / "case_index.json", {"scope": "development only; categories require manual review", "cases": all_cases})
    summary["figures"] = [] if args.no_plots else export_figures(summary, output)
    write_json(output / "summary.json", summary)
    (output / "development_report.md").write_text(markdown_report(summary), encoding="utf-8")
    print(json.dumps({"baseline_planned_per_condition": 20, "candidate_runs": len(summary["tuning"]),
                      "output_directory": str(output), "task_completion": "pending_official_interface"}))


if __name__ == "__main__":
    main()
