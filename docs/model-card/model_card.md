# AegisAI Model Card

## Model Overview
- **Target Base Checkpoint**: `Qwen/Qwen2.5-0.5B-Instruct` (CPU smoke) / `Qwen/Qwen2.5-1.5B-Instruct` (GPU QLoRA)
- **License**: Apache-2.0 (verify exact Hugging Face revision before pinning for GPU run)
- **Method**: QLoRA SFT (NF4 4-bit frozen base, double quantization, `target_modules="all-linear"`, `r=16`, `lora_alpha=32`, `lora_dropout=0.05`, `lr=2e-4`)
- **Supervision**: Assistant-only target token masking (`IGNORE_INDEX=-100` on system/user prompt tokens)

## Hardware & Training Status
- **Training Environment**: Kaggle GPU T4 x2 (NF4 4-bit QLoRA, `Qwen/Qwen2.5-0.5B-Instruct`, `r=16`, `lora_alpha=32`, 2 epochs, 88 optimizer steps).
- **Status**: **Completed** (`status=completed`, `mlflow_run_id=c0a3ab86ade64b79b5a7619bc5908085`, `train_loss=0.8287`).
- **Saved Adapter**: `checkpoints/aegis-invoice-qlora/adapter_model.safetensors` and `adapter_config.json`.
