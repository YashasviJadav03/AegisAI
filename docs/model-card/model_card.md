# AegisAI Model Card

## Model Overview
- **Target Base Checkpoint**: `Qwen/Qwen2.5-0.5B-Instruct` (CPU smoke) / `Qwen/Qwen2.5-1.5B-Instruct` (GPU QLoRA)
- **License**: Apache-2.0 (verify exact Hugging Face revision before pinning for GPU run)
- **Method**: QLoRA SFT (NF4 4-bit frozen base, double quantization, `target_modules="all-linear"`, `r=16`, `lora_alpha=32`, `lora_dropout=0.05`, `lr=2e-4`)
- **Supervision**: Assistant-only target token masking (`IGNORE_INDEX=-100` on system/user prompt tokens)

## Hardware & Training Status
- **Current Environment**: CPU-only (16 GB RAM, no CUDA GPU detected).
- **Status**: Training-ready pipeline implemented, verified with unit tests (token masking, truncation guard, teacher audit, MLflow logging). No GPU weights have been fabricated.
- **Next Step for GPU**: Run `python scripts/train_qlora.py --config configs/train/default.yaml --smoke-test` on a 16-24 GB CUDA GPU environment with `pip install -e '.[gpu]'`.
