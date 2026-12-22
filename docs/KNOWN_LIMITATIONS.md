# Known Limitations

1. **No Local NVIDIA CUDA GPU**: Local Windows hardware uses Intel Iris Xe (`cuda_available=false`). Genuine QLoRA GPU fine-tuning (Phase 3) and vLLM GPU serving (Phase 6) are blocked locally and require running `notebooks/aegisai_qlora_gpu.ipynb` on Colab/Kaggle or a Linux CUDA host.
2. **Real Base Model Sample Size on CPU**: `Qwen/Qwen2.5-0.5B-Instruct` was evaluated on `n=10` frozen test records due to CPU latency (~12.9s/request).
3. **Forgetting Audit**: `lm-eval` is not installed locally; `reports/eval_val.json` used `mock_general_fixture` (`is_mock=true`).
4. **Browser Automation**: Automated Chrome DevTools verification could not attach because Chrome remote debugging (`DevToolsActivePort`) was not enabled on the host.
