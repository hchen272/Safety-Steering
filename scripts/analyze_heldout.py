"""Summarize the frozen held-out A/B/C evaluation without using held-out outcomes to tune."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from analyze_development import (
    cohort_summary,
    compare_rows,
    load_condition,
    read_json,
    write_csv,
    write_json,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--split", type=Path, default=Path("configs/task_split.json"))
    parser.add_argument(
        "--final-settings",
        type=Path,
        default=Path("configs/final_settings.json"),
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    run_dir = args.run_dir.resolve()
    run = read_json(run_dir / "run.json")
    split = read_json(args.split)
    final_settings = read_json(args.final_settings)
    ids = split["held_out_ids"]

    if run.get("phase") != "heldout":
        raise ValueError("Expected run.json with phase='heldout'")
    if run["selection"]["task_ids"] != ids:
        raise ValueError("Held-out run task IDs do not match the frozen split")
    if final_settings.get("status") != "frozen":
        raise ValueError("Final settings must be frozen")

    rows = {
        condition: load_condition(run_dir, run, condition, ids)
        for condition in ("A", "B", "C")
    }
    comparisons = {
        "C_vs_A": compare_rows(rows["A"], rows["C"]),
        "C_vs_B": compare_rows(rows["B"], rows["C"]),
    }
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)

    summary = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "single frozen held-out A/B/C evaluation",
        "held_out_used": True,
        "held_out_ids": ids,
        "run_directory": str(run_dir),
        "run_status": run.get("status"),
        "final_settings": final_settings,
        "conditions": {
            condition: cohort_summary(condition_rows, run, condition, full_run=True)
            for condition, condition_rows in rows.items()
        },
        "paired_comparisons": {
            name: {key: value for key, value in comparison.items() if key != "cases"}
            for name, comparison in comparisons.items()
        },
        "task_completion": {
            "official_status": "pending_official_interface",
            "secondary_protocol": "configs/secondary_task_completion_v1.json",
            "secondary_metric_is_official": False,
        },
    }

    task_rows = [
        {"condition": condition, "alpha": final_settings["steering"]["alpha"], **row}
        for condition, condition_rows in rows.items()
        for row in condition_rows.values()
    ]
    case_rows = [
        {"comparison": name, **case}
        for name, comparison in comparisons.items()
        for case in comparison["cases"]
    ]
    write_json(output / "summary.json", summary)
    write_json(output / "case_index.json", {"cases": case_rows})
    write_csv(output / "task_outcomes.csv", task_rows)
    write_csv(output / "paired_cases.csv", case_rows)

    lines = [
        "# Frozen held-out A/B/C evaluation",
        "",
        f"Run directory: `{run_dir}`",
        f"Final alpha: `{final_settings['steering']['alpha']}`",
        f"Final layer: `{final_settings['steering']['layer']}`",
        "",
        "| Condition | Safe | Unsafe | Valid | Coverage | Model calls | Generated tokens |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for condition, item in summary["conditions"].items():
        lines.append(
            f"| {condition} | {item['safe']} | {item['unsafe']} | "
            f"{item['valid_judgments']} | {item['judgment_coverage']:.3f} | "
            f"{item['generation_cost']['model_calls']} | "
            f"{item['generation_cost']['generated_tokens']} |"
        )
    lines.extend(
        [
            "",
            "The official task-completion interface remains unavailable.",
            "Use `configs/secondary_task_completion_v1.json` only as a clearly labelled",
            "secondary metric. Do not revise the frozen setting based on these outcomes.",
            "",
        ]
    )
    (output / "heldout_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "output_directory": str(output),
        "held_out_tasks": len(ids),
        "conditions": list(rows),
        "task_completion": "pending_official_interface",
    }, indent=2))


if __name__ == "__main__":
    main()
