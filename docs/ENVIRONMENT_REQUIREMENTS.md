# AegisAI Environment Requirements

## 1. Current Local Environment (Audited via `scripts/diagnose_env.py`)
- **OS**: Windows 10 (AMD64) — Intel Core i5-1340P, 16 GB RAM, Intel Iris Xe integrated graphics
- **Python**: `3.10.11` (`.venv`)
- **NVIDIA GPU / CUDA**: None (`nvidia_smi_found=false`, `cuda_available=false`)
- **Installed Core Packages**: `mlflow 2.22.5`, `xgboost 2.1.4`, `scikit-learn 1.7.2`, `fastapi 0.162.5`, `pydantic 2.14.4`, `sqlalchemy 2.0.59`
- **Missing ML/GPU Packages**: `torch`, `transformers`, `peft`, `trl`, `bitsandbytes`, `vllm`, `datasets`, `accelerate`, `lm-eval`

## 2. Requirements by Phase
| Phase | Capability | Required Environment | Current Status |
|---|---|---|---|
| **Phase 0–1** | Audit, dataset validation, leakage checks, formatting | Python 3.10–3.13, CPU | **Ready** |
| **Phase 2** | Real base model inference (CPU) | `pip install -e ".[cpu-llm]"` (`torch`, `transformers`) + ~1–3 GB disk/RAM for `Qwen2.5-0.5B-Instruct` / `1.5B` | **Pending install (`[cpu-llm]`)** |
| **Phase 3** | Genuine QLoRA GPU fine-tuning | Linux/WSL2 or Colab/Kaggle with NVIDIA CUDA GPU (16–24 GB VRAM) + `pip install -e ".[gpu]"` | **Blocked locally (no NVIDIA GPU)** |
| **Phase 6** | vLLM GPU serving & quantization benchmarks | Linux x86_64 + CUDA GPU + `vllm` | **Blocked locally (Windows + no NVIDIA GPU)** |
