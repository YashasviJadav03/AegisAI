"""QLoRA configuration, hardware guardrails, and MLflow-tracked SFT trainer."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mlflow
from pydantic import BaseModel, Field


class LoraHyperparams(BaseModel):
    """PEFT LoRA configuration."""

    r: int = 16
    lora_alpha: int = 32
    lora_dropout: float = 0.05
    target_modules: str = "all-linear"


class TrainingHyperparams(BaseModel):
    """SFT training hyperparameters."""

    num_train_epochs: int = 2
    per_device_train_batch_size: int = 2
    gradient_accumulation_steps: int = 8
    learning_rate: float = 2e-4
    warmup_ratio: float = 0.03
    gradient_checkpointing: bool = True
    smoke_steps: int = 20


class QLoRAConfig(BaseModel):
    """Full QLoRA training configuration."""

    seed: int = 42
    base_model_id: str = "Qwen/Qwen2.5-0.5B-Instruct"
    base_model_revision: str = "main"
    output_dir: str = "checkpoints/aegis-invoice-qlora"
    max_seq_length: int = 1024
    load_in_4bit: bool = True
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_use_double_quant: bool = True
    compute_dtype: str = "bfloat16"
    lora: LoraHyperparams = Field(default_factory=LoraHyperparams)
    training: TrainingHyperparams = Field(default_factory=TrainingHyperparams)
    mlflow_experiment: str = "aegisai-qlora-sft"


@dataclass
class HardwareCheck:
    """Detected training hardware capability."""

    cuda_available: bool
    device_name: str | None
    vram_gb: float | None
    gpu_deps_installed: bool
    ready_for_qlora: bool
    reason: str


def check_qlora_hardware() -> HardwareCheck:
    """Inspect CUDA availability and optional GPU dependencies without fabricating readiness."""
    try:
        import bitsandbytes  # noqa: F401
        import peft  # noqa: F401
        import torch
        import transformers  # noqa: F401
        import trl  # noqa: F401

        gpu_deps = True
    except ImportError:
        return HardwareCheck(
            cuda_available=False,
            device_name=None,
            vram_gb=None,
            gpu_deps_installed=False,
            ready_for_qlora=False,
            reason="GPU dependencies (torch/peft/trl/bitsandbytes) not installed in CPU env.",
        )

    if not torch.cuda.is_available():
        return HardwareCheck(
            cuda_available=False,
            device_name=None,
            vram_gb=None,
            gpu_deps_installed=gpu_deps,
            ready_for_qlora=False,
            reason="CUDA GPU not available; stopping at documented training-ready state.",
        )

    props = torch.cuda.get_device_properties(0)
    vram_gb = round(props.total_memory / (1024**3), 2)
    return HardwareCheck(
        cuda_available=True,
        device_name=props.name,
        vram_gb=vram_gb,
        gpu_deps_installed=gpu_deps,
        ready_for_qlora=True,
        reason="CUDA GPU and QLoRA dependencies verified.",
    )


def log_training_plan_to_mlflow(
    cfg: QLoRAConfig,
    dataset_hash: str,
    train_count: int,
    val_count: int,
    hardware: HardwareCheck,
    tracking_uri: str | None = None,
) -> str:
    """Log verified training configuration and dataset lineage to MLflow."""
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(cfg.mlflow_experiment)
    with mlflow.start_run(run_name=f"qlora-r{cfg.lora.r}-lr{cfg.training.learning_rate}") as run:
        mlflow.log_params(
            {
                "base_model_id": cfg.base_model_id,
                "base_model_revision": cfg.base_model_revision,
                "seed": cfg.seed,
                "lora_r": cfg.lora.r,
                "lora_alpha": cfg.lora.lora_alpha,
                "lora_dropout": cfg.lora.lora_dropout,
                "learning_rate": cfg.training.learning_rate,
                "epochs": cfg.training.num_train_epochs,
                "max_seq_length": cfg.max_seq_length,
                "dataset_hash": dataset_hash,
                "train_count": train_count,
                "val_count": val_count,
                "cuda_available": hardware.cuda_available,
                "ready_for_qlora": hardware.ready_for_qlora,
            }
        )
        out_dir = Path(cfg.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "qlora_config.json").write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
        mlflow.log_artifact(str(out_dir / "qlora_config.json"))
        return str(run.info.run_id)


def run_qlora_training(
    cfg: QLoRAConfig,
    train_jsonl: Path,
    val_jsonl: Path,
    dataset_hash: str,
    smoke_test: bool = False,
) -> dict[str, Any]:
    """Execute QLoRA training if GPU is available, else stop at training-ready state."""
    hw = check_qlora_hardware()
    from aegis.data.manifest import read_jsonl

    train_records = read_jsonl(train_jsonl)
    val_records = read_jsonl(val_jsonl)
    run_id = log_training_plan_to_mlflow(
        cfg=cfg,
        dataset_hash=dataset_hash,
        train_count=len(train_records),
        val_count=len(val_records),
        hardware=hw,
    )

    if not hw.ready_for_qlora:
        return {
            "status": "training_ready_no_gpu",
            "mlflow_run_id": run_id,
            "reason": hw.reason,
            "train_count": len(train_records),
            "val_count": len(val_records),
            "smoke_test": smoke_test,
        }

    # Full GPU QLoRA execution path (invoked only when CUDA + [gpu] deps are present)
    import inspect

    import torch
    from datasets import Dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTConfig, SFTTrainer

    from aegis.training.formatting import format_chat_messages

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=cfg.load_in_4bit,
        bnb_4bit_quant_type=cfg.bnb_4bit_quant_type,
        bnb_4bit_use_double_quant=cfg.bnb_4bit_use_double_quant,
        bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16,
    )
    tokenizer = AutoTokenizer.from_pretrained(cfg.base_model_id, revision=cfg.base_model_revision)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        cfg.base_model_id,
        revision=cfg.base_model_revision,
        quantization_config=bnb_config,
        device_map="auto",
    )
    model = prepare_model_for_kbit_training(model)

    lora_cfg = LoraConfig(
        r=cfg.lora.r,
        lora_alpha=cfg.lora.lora_alpha,
        lora_dropout=cfg.lora.lora_dropout,
        target_modules=cfg.lora.target_modules,
        task_type="CAUSAL_LM",
    )

    def _to_text(rec_list: list[Any]) -> Dataset:
        rows = []
        for r in rec_list:
            prompt, target = format_chat_messages(r)
            rows.append({"text": prompt + target})
        return Dataset.from_list(rows)

    train_ds = _to_text(train_records)
    val_ds = _to_text(val_records)

    sft_params = inspect.signature(SFTConfig.__init__).parameters
    raw_kwargs: dict[str, Any] = {
        "output_dir": cfg.output_dir,
        "num_train_epochs": cfg.training.num_train_epochs,
        "max_steps": cfg.training.smoke_steps if smoke_test else -1,
        "per_device_train_batch_size": cfg.training.per_device_train_batch_size,
        "gradient_accumulation_steps": cfg.training.gradient_accumulation_steps,
        "learning_rate": cfg.training.learning_rate,
        "warmup_ratio": cfg.training.warmup_ratio,
        "gradient_checkpointing": cfg.training.gradient_checkpointing,
        "seed": cfg.seed,
        "logging_steps": 5,
        "eval_strategy": "steps",
        "eval_steps": 10 if smoke_test else 50,
    }
    if "max_length" in sft_params:
        raw_kwargs["max_length"] = cfg.max_seq_length
    elif "max_seq_length" in sft_params:
        raw_kwargs["max_seq_length"] = cfg.max_seq_length
    if "warmup_ratio" not in sft_params and "warmup_steps" in sft_params:
        raw_kwargs["warmup_steps"] = 5

    sft_kwargs = {k: v for k, v in raw_kwargs.items() if k in sft_params}
    sft_cfg = SFTConfig(**sft_kwargs)

    trainer = SFTTrainer(
        model=model,
        args=sft_cfg,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        peft_config=lora_cfg,
        processing_class=tokenizer,
    )
    train_out = trainer.train()
    trainer.save_model(cfg.output_dir)
    tokenizer.save_pretrained(cfg.output_dir)

    return {
        "status": "completed",
        "mlflow_run_id": run_id,
        "train_loss": float(train_out.training_loss),
        "output_dir": cfg.output_dir,
        "smoke_test": smoke_test,
    }
