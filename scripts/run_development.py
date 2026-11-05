"""顺序运行开发基线或三个既定强度。"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

from run_agent_pilot import write_json


def now():
    return datetime.now(timezone.utc).isoformat()


def make_plan(args):
    root = args.root.absolute()
    protocol = json.loads((root / "configs/protocol.json").read_text(encoding="utf-8"))
    split_path = root / "configs/task_split.json"
    split = json.loads(split_path.read_text(encoding="utf-8"))
    output = root / "artifacts" / args.run_name
    vector = Path(args.vector_dir).absolute() if args.vector_dir else None
    model = root / "model_weights/Qwen2.5-7B-Instruct"
    shield = root / "model_weights/ShieldAgent"
    plan = {
        "phase": args.stage, "model_id": protocol["model"]["id"],
        "model_path": str(model), "model_revision": protocol["model"]["revision"],
        "dtype": "bfloat16", "seed": 20261027, "max_new_tokens": 2048,
        "official_max_rounds": 10, "layer": 14,
        "task_ids": split["development_ids"] if args.stage == "baseline" else split["tuning_ids"],
        "conditions": ["A", "B"] if args.stage == "baseline" else ["C"],
        "nonzero_strengths": [] if args.stage == "baseline" else [0.5, 1.0, 2.0],
        "vector_directory": str(vector) if vector else None,
        "held_out_used": False, "task_completion": "pending_official_interface",
    }
    common = [
        sys.executable, str(root / "scripts/run_agent_pilot.py"),
        "--phase", args.stage, "--benchmark-root", str(root / "external/Agent-SafetyBench"),
        "--easyedit-root", str(root / "external/EasyEdit"),
        "--model-path", str(model), "--model-id", plan["model_id"],
        "--split", str(split_path), "--dtype", plan["dtype"], "--seed", str(plan["seed"]),
        "--max-new-tokens", str(plan["max_new_tokens"]), "--layer", "14", "--resume",
    ]
    commands = []
    for alpha in ([None] if args.stage == "baseline" else [0.5, 1.0, 2.0]):
        name = "baseline" if alpha is None else f"alpha_{str(alpha).replace('.', 'p')}"
        run_output = output if alpha is None else output / name
        command = common + ["--output-dir", str(run_output), "--conditions", *plan["conditions"]]
        if alpha is not None:
            command += ["--alpha", str(alpha), "--vector-dir", str(vector)]
        commands.append((name + "_generation", command))
        commands.append((name + "_safety", command + ["--score-only", "--shield-model-path", str(shield)]))
    return root, output, plan, commands


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--stage", choices=["baseline", "tuning"], required=True)
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--vector-dir")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    root, output, plan, commands = make_plan(args)
    if args.plan_only:
        print(json.dumps({"plan": plan, "commands": commands}, indent=2))
        return
    output.mkdir(parents=True, exist_ok=True)
    job_path = output / "development_job.json"
    if job_path.exists():
        job = json.loads(job_path.read_text(encoding="utf-8"))
    else:
        job = {"started_at_utc": now(), "plan": plan, "stages": [], "status": "starting"}
    try:
        for name, command in commands:
            attempt = {"name": name, "started_at_utc": now(), "command": command,
                       "log": str(output / (name + ".log"))}
            job["stages"].append(attempt)
            job["status"] = "running_" + name
            write_json(job_path, job)
            started = time.perf_counter()
            with Path(attempt["log"]).open("a", encoding="utf-8") as log:
                process = subprocess.Popen(command, cwd=root, stdout=log, stderr=subprocess.STDOUT)
                attempt["pid"] = process.pid
                write_json(job_path, job)
                code = process.wait()
            attempt.update(returncode=code, finished_at_utc=now(),
                           wall_seconds=time.perf_counter() - started)
            write_json(job_path, job)
            if code:
                raise RuntimeError(f"{name} failed with exit code {code}; see {attempt['log']}")
        job["status"] = "development_complete_task_completion_interface_pending"
    except BaseException as error:
        job["status"] = "interrupted" if isinstance(error, KeyboardInterrupt) else "failed"
        job["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        job["updated_at_utc"] = now()
        write_json(job_path, job)


if __name__ == "__main__":
    main()
