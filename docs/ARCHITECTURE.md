# AegisAI Architecture

```
Offline:
  generate_data.py -> validate_dataset.py (leakage=0) -> prepare_sft_data.py
  -> train_qlora.py (MLflow) -> evaluate.py (forgetting + registry gate)
  -> train_router.py (GroupKFold + isotonic calibration) -> final_experiment.py

Online:
  POST /v1/extract -> Rate Limiter & Auth -> Exact Normalized Cache
  -> Pre-Inference Featurizer (10 features) -> Calibrated XGBoost Utility Router
  -> Model Adapter (Transformers / PEFT / vLLM / RuleParser / Mock)
  -> Pydantic v2 + Minor-Unit Math Gate -> Bounded 1x Fallback -> SQLAlchemy Trace
```
