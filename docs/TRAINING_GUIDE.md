# AegisAI Training Guide

## 1. Dataset Preparation & Validation
```bash
python scripts/generate_data.py --config configs/data/default.yaml
python scripts/validate_dataset.py
python scripts/prepare_sft_data.py
```

## 2. QLoRA Configuration (`configs/train/default.yaml`)
- **Base model**: `Qwen/Qwen2.5-0.5B-Instruct` (CPU/smoke) or `Qwen/Qwen2.5-1.5B-Instruct` (16–24 GB VRAM)
- **Quantization**: 4-bit NF4, double quantization, `bfloat16` if supported else `float16`
- **LoRA**: `r=16`, `lora_alpha=32`, `lora_dropout=0.05`, `target_modules="all-linear"`
- **Supervision**: Assistant-only target token masking (`IGNORE_INDEX=-100` on prompt tokens, verified in `tests/unit/test_training_pipeline.py`)

## 3. Smoke Test & Full Training
```bash
python scripts/train_qlora.py --config configs/train/default.yaml --smoke-test
python scripts/train_qlora.py --config configs/train/default.yaml
```
If no CUDA GPU is available, `train_qlora.py` logs the configuration to MLflow and exits cleanly with `status="training_ready_no_gpu"` without fabricating weights.
