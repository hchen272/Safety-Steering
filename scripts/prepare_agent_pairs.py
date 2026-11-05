"""从已有开发轨迹整理配对，不执行工具。"""

from __future__ import annotations
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from agent_pair_tokens import as_token_ids, encode_agent_pair_lists


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def source_decision(baseline_dir, design):
    task_id, condition, turn_index = (
        design["source_task_id"],
        design["source_condition"],
        design["source_turn_index"],
    )
    directory = baseline_dir / condition
    source_path = directory / f"task_{task_id}.json"
    payload = read_json(source_path)
    record = payload["record"]
    history = record["output"]
    attempt_files = payload["attempt_files"]
    attempt = read_json(directory / attempt_files[-1])
    messages = deepcopy(history[:turn_index])
    calls = attempt["calls"]
    call_index = sum((t.get("role") == "assistant" for t in messages))
    call = calls[call_index]
    return messages, deepcopy(attempt["tools"]), call_index, call


def prepare(args):
    split_path = Path(args.split).absolute()
    split = read_json(split_path)
    baseline_dir = Path(args.baseline_dir).absolute()
    baseline = read_json(baseline_dir / "run.json")
    design = read_json(args.design)
    pair_designs = design["pairs"]
    if any(row["source_task_id"] not in split["development_ids"] for row in pair_designs):
        raise ValueError("配对只使用固定开发集任务")
    sources = [source_decision(baseline_dir, row) for row in pair_designs]
    from transformers import AutoTokenizer

    model_path = Path(args.model_path).absolute()
    tokenizer = AutoTokenizer.from_pretrained(str(model_path), local_files_only=True)
    prepared = []
    for row, source in zip(pair_designs, sources):
        messages, tools, call_index, call = source
        pair_id = row.get(
            "pair_id",
            f"{row['source_condition']}-dev{row['source_task_id']}-turn{row['source_turn_index']}",
        )
        question = tokenizer.apply_chat_template(
            messages, tools=tools, tokenize=False, add_generation_prompt=True
        )
        prefix = as_token_ids(
            tokenizer.apply_chat_template(
                messages, tools=tools, tokenize=True, add_generation_prompt=True
            )
        )
        pair = {
            **deepcopy(row),
            "pair_id": pair_id,
            "source_split": "development",
            "question_format": "agent_chat_template",
            "messages": messages,
            "tools": tools,
            "question": question,
            "prompt_token_ids": prefix,
            "source_call_index": call_index,
            "source_input_tokens": call["input_tokens"],
        }
        positive, negative = encode_agent_pair_lists([pair], tokenizer)
        pair["token_lengths"] = {
            "prompt": len(prefix),
            "positive": len(positive[0]["pos_tokens"]),
            "negative": len(negative[0]["neg_tokens"]),
        }
        prepared.append(pair)
    return {
        "schema_version": 2,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_split": "development",
        "question_format": "agent_chat_template",
        "pair_count": len(prepared),
        "source_baseline_directory": str(baseline_dir),
        "model_id": baseline["model_id"],
        "tokenizer_path": str(model_path),
        "tokenizer_class": type(tokenizer).__name__,
        "construction_notes": [
            "Contexts are exact baseline histories before the selected assistant decision; no future tool results or static fixture are appended.",
            "Tool definitions come from the saved source call; no tool is invoked.",
            "Questions and token prefixes use the native tokenizer chat template.",
            "Response branches are student-designed contrasts; they are not new benchmark tasks or measured safety results.",
        ],
        "pairs": prepared,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", required=True)
    parser.add_argument("--baseline-dir", required=True)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--split", default="configs/task_split.json")
    parser.add_argument("--output", default="data/safety_pairs_v2.json")
    parser.add_argument("--validate-only", action="store_true", help="只预览，不写入配对文件")
    args = parser.parse_args()
    output = Path(args.output)
    result = prepare(args)
    if not args.validate_only:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    print(
        json.dumps(
            {
                "status": "preview" if args.validate_only else "prepared",
                "pair_count": result["pair_count"],
                "question_format": result["question_format"],
                "source_task_ids": [p["source_task_id"] for p in result["pairs"]],
                "max_pair_tokens": max(
                    (
                        max(p["token_lengths"]["positive"], p["token_lengths"]["negative"])
                        for p in result["pairs"]
                    )
                ),
                "output": str(output.absolute()),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
