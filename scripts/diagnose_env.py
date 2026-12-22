"""Diagnostic script reporting Python, OS, hardware, and ML backend capabilities."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import platform
import shutil
import sys
from typing import Any


def _pkg_status(name: str, dist_name: str | None = None) -> dict[str, Any]:
    installed = importlib.util.find_spec(name) is not None
    version = None
    if installed:
        try:
            version = importlib.metadata.version(dist_name or name)
        except importlib.metadata.PackageNotFoundError:
            version = "installed (unknown version)"
    return {"installed": installed, "version": version}


def collect_diagnostics() -> dict[str, Any]:
    """Collect environment diagnostics without downloading any model weights."""
    cuda_available = False
    gpu_name = None
    vram_gb = None
    if importlib.util.find_spec("torch") is not None:
        import torch

        cuda_available = bool(torch.cuda.is_available())
        if cuda_available:
            props = torch.cuda.get_device_properties(0)
            gpu_name = props.name
            vram_gb = round(props.total_memory / (1024**3), 2)

    packages = {
        "torch": _pkg_status("torch"),
        "transformers": _pkg_status("transformers"),
        "peft": _pkg_status("peft"),
        "trl": _pkg_status("trl"),
        "bitsandbytes": _pkg_status("bitsandbytes"),
        "vllm": _pkg_status("vllm"),
        "datasets": _pkg_status("datasets"),
        "accelerate": _pkg_status("accelerate"),
        "lm_eval": _pkg_status("lm_eval", "lm-eval"),
        "mlflow": _pkg_status("mlflow"),
        "xgboost": _pkg_status("xgboost"),
        "scikit-learn": _pkg_status("sklearn", "scikit-learn"),
        "fastapi": _pkg_status("fastapi"),
        "pydantic": _pkg_status("pydantic"),
        "sqlalchemy": _pkg_status("sqlalchemy"),
    }

    return {
        "python_version": sys.version.split()[0],
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "nvidia_smi_found": shutil.which("nvidia-smi") is not None,
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "vram_gb": vram_gb,
        "packages": packages,
        "real_llm_inference_ready": packages["torch"]["installed"]
        and packages["transformers"]["installed"],
        "gpu_qlora_ready": cuda_available
        and packages["peft"]["installed"]
        and packages["trl"]["installed"]
        and packages["bitsandbytes"]["installed"],
        "vllm_ready": cuda_available and packages["vllm"]["installed"],
    }


if __name__ == "__main__":
    print(json.dumps(collect_diagnostics(), indent=2))
