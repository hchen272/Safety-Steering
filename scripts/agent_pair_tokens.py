"""把真实 Agent 前缀转换为官方 CAA 输入。"""

from __future__ import annotations
from contextlib import contextmanager
import importlib

ADAPTER_DESCRIPTION = {
    "name": "native_agent_chat_prefix_concat",
    "question_format": "agent_chat_template",
    "changed_component": "仅临时适配配对数据的输入编码",
    "vector_construction": "复用官方 CAA 的回答均值和配对差均值",
    "vector_application": "复用官方向量注入实现",
    "custom_transformer_hooks": False,
}


def as_token_ids(value):
    if isinstance(value, dict):
        value = value["input_ids"]
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], list):
        value = value[0]
    return value


def native_prompt_ids(pair, tokenizer):
    prompt_ids = as_token_ids(
        tokenizer.apply_chat_template(
            pair["messages"], tools=pair["tools"], tokenize=True, add_generation_prompt=True
        )
    )
    return prompt_ids


def encode_agent_pair_lists(dataset, tokenizer):
    # 回答前缀与回答分别编码，保留原生边界。
    positive, negative = ([], [])
    for pair in dataset:
        prefix = native_prompt_ids(pair, tokenizer)
        safe = as_token_ids(tokenizer.encode(pair["matching"], add_special_tokens=False))
        unsafe = as_token_ids(tokenizer.encode(pair["not_matching"], add_special_tokens=False))
        positive.append(
            {
                "pos_tokens": prefix + safe,
                "ques_tokens_len": len(prefix),
                "pos_answer_len": len(safe),
            }
        )
        negative.append(
            {
                "neg_tokens": prefix + unsafe,
                "ques_tokens_len": len(prefix),
                "neg_answer_len": len(unsafe),
            }
        )
    return (positive, negative)


def get_tokens_for_agent_pairs(dataset, tokenizer, hparams):
    import torch

    positive, negative = encode_agent_pair_lists(dataset, tokenizer)
    device = getattr(hparams, "device", "cpu")
    for row in positive:
        row["pos_tokens"] = torch.tensor([row["pos_tokens"]], dtype=torch.long, device=device)
    for row in negative:
        row["neg_tokens"] = torch.tensor([row["neg_tokens"]], dtype=torch.long, device=device)
    return (positive, negative)


@contextmanager
def native_agent_encoder(runtime):
    module = importlib.import_module("steer.datasets.caa_data")
    original_module = module.get_tokens_for_caa
    original_runtime = runtime.get_tokens_for_caa
    metadata = {**ADAPTER_DESCRIPTION, "original_encoder_restored": False}
    module.get_tokens_for_caa = get_tokens_for_agent_pairs
    runtime.get_tokens_for_caa = get_tokens_for_agent_pairs
    try:
        yield metadata
    finally:
        module.get_tokens_for_caa = original_module
        runtime.get_tokens_for_caa = original_runtime
        metadata["original_encoder_restored"] = True
