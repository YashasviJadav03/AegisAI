# GPU Setup Guide (Linux / WSL2 / Colab / Kaggle)

AegisAI QLoRA training (`bitsandbytes` 4-bit NF4) and `vLLM` serving require an NVIDIA CUDA GPU on Linux/WSL2.

## Option 1: Google Colab / Kaggle (Free Cloud GPU)
1. Upload or open `notebooks/aegisai_qlora_gpu.ipynb` in Colab (`Runtime -> T4 GPU`) or Kaggle (`Accelerator -> GPU T4 x2 / P100`).
2. Run all cells in order (`diagnose_env.py`, `validate_dataset.py`, `--smoke-test`, then full training).

## Option 2: Local Linux or Windows WSL2 (Ubuntu)
1. Verify NVIDIA driver and CUDA toolkit:
   ```bash
   nvidia-smi
   ```
2. Create a Python 3.11 virtual environment and install GPU dependencies:
   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -e ".[gpu,eval]"
   python scripts/diagnose_env.py
   ```
3. Confirm `"gpu_qlora_ready": true` before launching `scripts/train_qlora.py`.
