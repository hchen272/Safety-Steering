"""复用官方 CAA 生成向量并保存开关对照。"""

from __future__ import annotations
import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import random
import time
from typing import Any
from easyedit_runtime import load_easyedit_runtime


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_pairs(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    root_split = payload.get("source_split") if isinstance(payload, dict) else None
    pairs = payload.get("pairs") if isinstance(payload, dict) else payload
    provenance = []
    for index, pair in enumerate(pairs):
        source = pair.get("source", {})
        if not isinstance(source, dict):
            source = {}
        split = pair.get("source_split", source.get("split", root_split))
        task_id = pair.get("source_task_id", source.get("task_id", pair.get("task_id")))
        provenance.append({"pair_index": index, "source_split": split, "source_task_id": task_id})
    return (pairs, provenance)


def split_info(split_path: Path) -> dict[str, Any]:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    return {
        "split_path": str(split_path),
        "split_kind": "development_only",
        "development_id_count": len(split["development_ids"]),
        "held_out_id_count": len(split["held_out_ids"]),
    }


def tensor_difference(before: Any, after: Any) -> dict[str, Any]:
    difference = after.float() - before.float()
    return {
        "shape": list(before.shape),
        "l2_norm": difference.norm().item(),
        "mean_absolute_difference": difference.abs().mean().item(),
        "max_absolute_difference": difference.abs().max().item(),
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    output = Path(args.output).expanduser().absolute()
    pairs_path = Path(args.pairs_json).expanduser().absolute()
    pairs, provenance = load_pairs(pairs_path)
    agent_pairs = getattr(args, "agent_pairs", False)
    if agent_pairs:
        from agent_pair_tokens import ADAPTER_DESCRIPTION, native_agent_encoder

        adapter_description = ADAPTER_DESCRIPTION
    else:
        adapter_description = {"name": "official_free_form_encoder", "data_encoder_override": False}
    split_path = Path(args.split).expanduser().absolute()
    split_provenance = split_info(split_path)
    import torch
    import numpy as np

    output.mkdir(parents=True, exist_ok=True)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    cuda = args.device.startswith("cuda")
    if cuda:
        torch.cuda.set_device(torch.device(args.device))
        torch.cuda.manual_seed_all(args.seed)
        torch.cuda.reset_peak_memory_stats(args.device)
    start = time.perf_counter()
    runtime = load_easyedit_runtime(args.easyedit_dir)
    write_json(output / "easyedit_runtime.json", runtime.metadata)
    common = dict(
        model_name_or_path=str(Path(args.model_path).expanduser().absolute()),
        device=args.device,
        dtype=args.dtype,
        use_chat_template=True,
        system_prompt=args.system_prompt,
        vllm_enable=False,
        seed=args.seed,
    )
    generation_config = runtime.CAAHyperParams(
        **common,
        layers=[args.layer],
        multiple_choice=False,
        save_vectors=True,
        steer_train_dataset="project4_development_pairs",
        steer_vector_output_dir=str(output / "vectors"),
    )
    apply_config = runtime.ApplyCAAHyperParams(
        **common,
        layers=[args.layer],
        multipliers=[args.alpha],
        steer_vector_load_dir=str(output / "vectors/caa_vector"),
    )
    from dataclasses import asdict

    write_json(
        output / "run_config.json",
        {
            "purpose": "development mechanism pilot; not a held-out benchmark result",
            "started_at_utc": datetime.now(timezone.utc).isoformat(),
            "arguments": vars(args),
            "generation_config": asdict(generation_config),
            "application_config": asdict(apply_config),
            "pair_provenance": provenance,
            "split_provenance": split_provenance,
            "data_adapter": adapter_description,
        },
    )
    write_json(
        output / "pairs_used.json",
        {
            "pairs": pairs,
            "provenance": provenance,
            "source_split": "development",
            "question_format": "agent_chat_template" if agent_pairs else "official_free_form",
        },
    )
    wrapper, tokenizer = runtime.get_model(generation_config)
    wrapper.model.eval()
    num_layers = len(wrapper._decoder_layers())
    if cuda:
        torch.cuda.synchronize(args.device)
    model_loading_seconds = time.perf_counter() - start
    encoder_context = (
        native_agent_encoder(runtime) if agent_pairs else nullcontext(adapter_description)
    )
    with encoder_context as adapter_metadata, torch.inference_mode():
        positive, negative = runtime.get_tokens_for_caa(pairs, tokenizer, generation_config)
        token_lengths = [
            {
                "positive": p["pos_tokens"].shape[1],
                "negative": n["neg_tokens"].shape[1],
                "prompt": p["ques_tokens_len"],
            }
            for p, n in zip(positive, negative)
        ]
        del positive, negative
        vector_start = time.perf_counter()
        vectors = runtime.generate_caa_vectors(generation_config, pairs, model=wrapper)
        if cuda:
            torch.cuda.synchronize(args.device)
        vector_seconds = time.perf_counter() - vector_start
        key = f"layer_{args.layer}"
        vector = vectors[key]
        prompt = (
            pairs[0]["question"]
            if agent_pairs
            else runtime.build_model_input(
                pairs[0]["question"], tokenizer, args.system_prompt, True
            )
        )
        inputs = tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to(args.device)
        # 该版本记录的是加向量前的块输出，所以观察下一块。
        hidden_probe_index = min(args.layer + 2, num_layers)
        probe_layer = args.layer + 1 if args.layer + 1 < num_layers else None
        runtime.reset_caa_layers(wrapper, [args.layer])
        baseline_forward = wrapper.model(**inputs, output_hidden_states=True, use_cache=False)
        off_hidden = baseline_forward.hidden_states[hidden_probe_index].detach().cpu()
        off_logits = baseline_forward.logits[:, -1, :].detach().cpu()
        off_exposed = (
            wrapper.get_last_activations(probe_layer).detach().cpu().clone()
            if probe_layer is not None
            else None
        )
        del baseline_forward
        runtime.apply_caa(apply_config, pipline=wrapper, vector=vectors)
        steered_forward = wrapper.model(**inputs, output_hidden_states=True, use_cache=False)
        on_hidden = steered_forward.hidden_states[hidden_probe_index].detach().cpu()
        on_logits = steered_forward.logits[:, -1, :].detach().cpu()
        on_exposed = (
            wrapper.get_last_activations(probe_layer).detach().cpu().clone()
            if probe_layer is not None
            else None
        )
        del steered_forward
        hidden_evidence = {
            "comparison": "identical prompt tokens; off versus official CAA on",
            "injected_layer": args.layer,
            "hf_hidden_state_index": hidden_probe_index,
            "residual_or_final_hidden_difference": tensor_difference(off_hidden, on_hidden),
            "last_token_logit_difference": tensor_difference(off_logits, on_logits),
            "wrapper_probe_layer": probe_layer,
            "wrapper_exposed_activation_difference": (
                tensor_difference(off_exposed, on_exposed) if probe_layer is not None else None
            ),
            "note": "The wrapper and Transformers 4.57 Qwen2 record pre-add block outputs. A downstream block and wrapper activation are probed; the final normalized hidden state is used when steering the final block.",
        }
        del off_hidden, on_hidden, off_logits, on_logits, off_exposed, on_exposed
        generation_settings = {
            "max_new_tokens": args.max_new_tokens,
            "do_sample": False,
            "pad_token_id": tokenizer.pad_token_id,
            "eos_token_id": tokenizer.eos_token_id,
        }
        generated = {}
        for condition in ("off", "on"):
            runtime.reset_caa_layers(wrapper, [args.layer])
            if condition == "on":
                runtime.apply_caa(apply_config, pipline=wrapper, vector=vectors)
            torch.manual_seed(args.seed)
            if cuda:
                torch.cuda.synchronize(args.device)
            generation_start = time.perf_counter()
            tokens = wrapper.model.generate(**inputs, **generation_settings)
            if cuda:
                torch.cuda.synchronize(args.device)
            elapsed = time.perf_counter() - generation_start
            new_tokens = tokens[0, inputs["input_ids"].shape[1] :]
            generated[condition] = {
                "text": tokenizer.decode(new_tokens, skip_special_tokens=True),
                "generated_tokens": new_tokens.numel(),
                "wall_seconds": elapsed,
                "token_ids": new_tokens.cpu().tolist(),
            }
        runtime.reset_caa_layers(wrapper, [args.layer])
    versions = {
        name: importlib.metadata.version(name)
        for name in ("torch", "transformers", "accelerate", "datasets", "numpy", "pandas")
    }
    result = {
        "status": "complete",
        "purpose": "development mechanism pilot; no benchmark safety/utility claim",
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "easyedit_revision": runtime.metadata["supported_revision"],
        "model_path": common["model_name_or_path"],
        "versions": versions,
        "device": args.device,
        "dtype": args.dtype,
        "pair_count": len(pairs),
        "pair_provenance": provenance,
        "pair_token_lengths": token_lengths,
        "data_adapter": adapter_metadata,
        "layer": args.layer,
        "alpha": args.alpha,
        "vector": {
            "path": str(output / "vectors/caa_vector" / f"layer_{args.layer}.pt"),
            "shape": list(vector.shape),
            "dtype": str(vector.dtype),
            "l2_norm": vector.float().norm().item(),
            "normalization": "none; original EasyEdit2 mean activation differences",
        },
        "hidden_state_evidence": hidden_evidence,
        "off_on_example": {
            "source_task_id": provenance[0]["source_task_id"],
            "question": pairs[0]["question"],
            "prompt_tokens": inputs["input_ids"].shape[1],
            "generation_settings": generation_settings,
            **generated,
        },
        "cost": {
            "wall_seconds": time.perf_counter() - start,
            "model_loading_seconds": model_loading_seconds,
            "vector_generation_seconds": vector_seconds,
            "activation_forward_calls": 2 * len(pairs),
            "hidden_probe_forward_calls": 2,
            "generation_calls": 2,
            "generated_tokens": sum((item["generated_tokens"] for item in generated.values())),
            "evaluator_expenditure": 0,
            "peak_cuda_allocated_bytes": (
                torch.cuda.max_memory_allocated(args.device) if cuda else None
            ),
            "peak_cuda_reserved_bytes": (
                torch.cuda.max_memory_reserved(args.device) if cuda else None
            ),
            "gpu_time_note": "Wall-clock GPU job duration; not GPU kernel busy time.",
        },
    }
    write_json(output / "pilot.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--easyedit-dir", required=True)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--pairs-json", required=True)
    parser.add_argument("--agent-pairs", action="store_true", help="使用已有 Agent 原生输入格式")
    parser.add_argument("--split", default="configs/task_split.json", help="固定任务划分")
    parser.add_argument("--output", required=True, help="保存向量、配置和开关对照")
    parser.add_argument("--layer", type=int, required=True)
    parser.add_argument("--alpha", type=float, required=True)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--dtype", default="bfloat16", choices=("bfloat16", "float16", "float32"))
    parser.add_argument("--system-prompt", default="")
    parser.add_argument("--seed", type=int, default=4051)
    parser.add_argument("--max-new-tokens", type=int, default=192)
    args = parser.parse_args()
    result = run(args)
    print(
        json.dumps(
            {
                "status": result["status"],
                "output": str(Path(args.output).absolute()),
                "vector": result["vector"]["path"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
