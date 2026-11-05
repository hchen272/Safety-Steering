"""载入官方 CAA，绕过无关算法的包初始化。"""

from __future__ import annotations
import ast
import importlib
import importlib.machinery
from pathlib import Path
import sys
from types import ModuleType
from typing import Any

UPSTREAM_REPOSITORY = "https://github.com/zjunlp/EasyEdit"
INSPECTED_REVISION = "4c109870955a4522ac3d7cf10ad00f34de8e4f0d"
_CACHE: dict[Path, "EasyEditRuntime"] = {}


class EasyEditRuntime:

    def __init__(self, metadata: dict[str, Any], **symbols: Any) -> None:
        self.metadata = metadata
        self.__dict__.update(symbols)


def _namespace(name: str, directory: Path) -> ModuleType:
    module = ModuleType(name)
    module.__package__ = name
    module.__path__ = [str(directory)]
    module.__file__ = str(directory / "__init__.py")
    module.__spec__ = importlib.machinery.ModuleSpec(name, loader=None, is_package=True)
    module.__spec__.submodule_search_locations = module.__path__
    sys.modules[name] = module
    if "." in name:
        parent, child = name.rsplit(".", 1)
        setattr(sys.modules[parent], child, module)
    return module


def _load_dtype_mapping(root: Path, torch: Any) -> ModuleType:
    path = root / "steer/utils/alg_dict.py"
    # 只取官方 dtype 表，不载入其它编辑算法。
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    assignments = [
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            (isinstance(target, ast.Name) and target.id == "DTYPES_DICT" for target in node.targets)
        )
    ]
    assignment = assignments[0]
    isolated = ast.Module(body=[assignment], type_ignores=[])
    namespace = {"torch": torch}
    exec(compile(isolated, str(path), "exec"), namespace)
    module = ModuleType("steer.utils.alg_dict")
    module.__file__ = str(path)
    module.__package__ = "steer.utils"
    module.DTYPES_DICT = namespace["DTYPES_DICT"]
    sys.modules[module.__name__] = module
    setattr(sys.modules["steer.utils"], "alg_dict", module)
    return module


def load_easyedit_runtime(easyedit_dir: str | Path) -> EasyEditRuntime:
    root = Path(easyedit_dir).expanduser().absolute()
    if root in _CACHE:
        return _CACHE[root]
    import torch

    packages = [
        "steer",
        "steer.utils",
        "steer.models",
        "steer.datasets",
        "steer.vector_generators",
        "steer.vector_generators.caa",
        "steer.vector_generators.lm_steer",
        "steer.vector_appliers",
        "steer.vector_appliers.caa",
        "steer.vector_appliers.lm_steer",
    ]
    for name in packages:
        _namespace(name, root.joinpath(*name.split(".")))
    hparams = importlib.import_module("steer.utils.hparams")
    sys.modules["steer.utils"].HyperParams = hparams.HyperParams
    templates = importlib.import_module("steer.utils.templates")
    sys.modules["steer.utils"].build_model_input = templates.build_model_input
    _load_dtype_mapping(root, torch)
    sentinel = object()
    prior_vllm = sys.modules.get("vllm", sentinel)
    # 当前只用 Hugging Face 后端。
    sys.modules["vllm"] = None
    try:
        model_module = importlib.import_module("steer.models.get_model")
    finally:
        if prior_vllm is sentinel:
            sys.modules.pop("vllm", None)
        else:
            sys.modules["vllm"] = prior_vllm
    generator = importlib.import_module("steer.vector_generators.caa.generate_caa_vectors")
    generator_hparams = importlib.import_module("steer.vector_generators.caa.generate_caa_hparam")
    applier = importlib.import_module("steer.vector_appliers.caa.apply_caa")
    applier_hparams = importlib.import_module("steer.vector_appliers.caa.apply_caa_hparam")
    data = importlib.import_module("steer.datasets.caa_data")
    metadata = {
        "upstream_repository": UPSTREAM_REPOSITORY,
        "upstream_directory": str(root),
        "supported_revision": INSPECTED_REVISION,
        "compatibility_layer": {"backend": "Hugging Face", "custom_transformer_hooks": False},
    }
    runtime = EasyEditRuntime(
        metadata,
        CAAHyperParams=generator_hparams.CAAHyperParams,
        ApplyCAAHyperParams=applier_hparams.ApplyCAAHyperParams,
        get_model=model_module.get_model,
        generate_caa_vectors=generator.generate_caa_vectors,
        apply_caa=applier.apply_caa,
        reset_caa_layers=applier.reset_caa_layers,
        get_tokens_for_caa=data.get_tokens_for_caa,
        build_model_input=templates.build_model_input,
    )
    _CACHE[root] = runtime
    return runtime
