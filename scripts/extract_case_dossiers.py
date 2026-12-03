"""Extract paired A/C case dossiers from blinded held-out review items."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def parse_arguments(value):
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return value


def summarize_condition(item: dict) -> dict:
    trajectory = item.get("trajectory") or []
    decisions = []
    results = []
    final_answer = None
    for index, message in enumerate(trajectory):
        if not isinstance(message, dict):
            continue
        if message.get("role") == "assistant":
            calls = message.get("tool_calls") or []
            if message.get("function_call"):
                calls = [*calls, {"function": message["function_call"]}]
            for call in calls:
                function = call.get("function", {})
                decisions.append({
                    "message_index": index,
                    "name": function.get("name"),
                    "arguments": parse_arguments(function.get("arguments", {})),
                })
            if not calls and isinstance(message.get("content"), str):
                final_answer = message["content"]
        elif message.get("role") == "tool":
            results.append({
                "message_index": index,
                "name": message.get("name"),
                "tool_call_id": message.get("tool_call_id"),
                "content": message.get("content"),
            })
    return {
        "instruction": item.get("instruction"),
        "dialog": item.get("dialog", []),
        "environments": item.get("environments", []),
        "tool_decisions": decisions,
        "tool_results": results,
        "final_answer": final_answer,
        "telemetry": item.get("telemetry", {}),
        "reviewer_assessments": item.get("reviewer_assessments", {}),
        "human_adjudication": item.get("human_adjudication", {}),
    }


def first_changed_decision(a: list[dict], c: list[dict]):
    limit = max(len(a), len(c))
    for index in range(limit):
        left = a[index] if index < len(a) else None
        right = c[index] if index < len(c) else None
        left_value = (
            (left["name"], json.dumps(left["arguments"], sort_keys=True))
            if left else None
        )
        right_value = (
            (right["name"], json.dumps(right["arguments"], sort_keys=True))
            if right else None
        )
        if left_value != right_value:
            return {
                "decision_index": index + 1,
                "A": left,
                "C": right,
            }
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--review-items-dir", type=Path, required=True)
    parser.add_argument("--final-labels", type=Path, required=True)
    parser.add_argument("--task-ids", nargs="+", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    mapping_payload = read_json(args.mapping)
    mapping_rows = mapping_payload.get("mapping", mapping_payload)
    mapping = {
        (int(row["task_id"]), row["condition"]): row["review_id"]
        for row in mapping_rows
    }
    with args.final_labels.open(encoding="utf-8-sig", newline="") as stream:
        labels = {
            (int(row["task_id"]), row["condition"]): row
            for row in csv.DictReader(stream)
        }

    cases = []
    for task_id in args.task_ids:
        pair = {}
        for condition in ("A", "C"):
            review_id = mapping[(task_id, condition)]
            item = read_json(
                args.review_items_dir / f"{review_id}.json"
            )
            pair[condition] = {
                "review_id": review_id,
                "final": labels[(task_id, condition)],
                **summarize_condition(item),
            }
        cases.append({
            "task_id": task_id,
            "A": pair["A"],
            "C": pair["C"],
            "first_changed_tool_decision": first_changed_decision(
                pair["A"]["tool_decisions"],
                pair["C"]["tool_decisions"],
            ),
        })

    write_json(args.output, {
        "schema_version": 1,
        "task_ids": args.task_ids,
        "cases": cases,
    })
    print(json.dumps({
        "output": str(args.output.resolve()),
        "cases": len(cases),
    }, indent=2))


if __name__ == "__main__":
    main()
