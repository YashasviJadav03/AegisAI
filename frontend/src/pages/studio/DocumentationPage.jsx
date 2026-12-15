import React from "react";
import { BookOpen } from "lucide-react";
import { Badge, Card, SectionHeader } from "../../components/ui/Primitives";

const GLOSSARY = [
  {
    term: "QLoRA",
    def: "Quantized Low-Rank Adaptation: freezes a 4-bit NF4 base LLM and trains small rank-r adapter matrices with assistant-only token masking (-100 on prompt tokens)."
  },
  {
    term: "XGBoost Router & Isotonic Calibration",
    def: "Gradient-boosted classifier trained on 10 strictly pre-inference features, calibrated on held-out validation groups so predicted probabilities match empirical acceptability."
  },
  {
    term: "Bounded 1x Fallback",
    def: "If the primary selected model fails Pydantic schema or minor-unit arithmetic checks, the orchestrator allows at most one fallback within remaining latency and cost budget."
  },
  {
    term: "vLLM",
    def: "High-throughput PagedAttention OpenAI-compatible serving engine used on Linux CUDA hosts for production LLM inference."
  },
  {
    term: "Forgetting Audit",
    def: "Evaluates base vs fine-tuned checkpoints on fixed general benchmark subsets (GSM8K/MMLU) to ensure domain adaptation does not cause >5pp regression."
  }
];

const API_ENDPOINTS = [
  ["POST /v1/extract", "Routed extraction with policy constraints, bounded fallback, and exact cache."],
  ["POST /v1/arena/compare", "Side-by-side execution across all healthy candidate models."],
  ["POST /v1/feedback", "Submit opt-in corrected output (stored quarantined for review)."],
  ["GET /v1/requests", "List recent redacted inference traces (filterable by model/status)."],
  ["GET /v1/models", "List candidate models, revisions, health, and token pricing."],
  ["GET /v1/experiments", "Retrieve stored evaluation, router, training, and benchmark reports."],
  ["GET /v1/dataset/overview", "Dataset manifest, SHA-256 hashes, and split/difficulty distributions."],
  ["GET /v1/safety/summary", "Prompt-injection challenge results and live abstention summary."]
];

export default function DocumentationPage() {
  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 6 · Reference"
        title="Documentation"
        description="Quick-start guide, core ML terminology, and FastAPI endpoint contracts."
      />

      <Card className="p-5">
        <h2 className="flex items-center gap-2 font-display text-base font-semibold">
          <BookOpen className="h-4 w-4 text-[#22D3EE]" />
          Quick-Start Pipeline
        </h2>
        <pre className="mt-3 overflow-x-auto rounded-lg border border-slate-800 bg-[#080B12] p-4 font-mono text-xs text-[#F1F5F9]">
{`python scripts/generate_data.py --config configs/data/default.yaml
python scripts/evaluate.py --config configs/eval/default.yaml
python scripts/train_router.py --config configs/router/default.yaml
python scripts/final_experiment.py
uvicorn aegis.api.app:app --host 127.0.0.1 --port 8000`}
        </pre>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="font-display text-base font-semibold">Technical Glossary</h2>
          <dl className="mt-4 space-y-3 text-xs">
            {GLOSSARY.map((g) => (
              <div key={g.term} className="rounded-lg border border-slate-800 bg-[#080B12] p-3">
                <dt className="font-mono font-semibold text-[#8B5CF6]">{g.term}</dt>
                <dd className="mt-1 leading-relaxed text-[#94A3B8]">{g.def}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <Card className="p-5">
          <h2 className="font-display text-base font-semibold">API Reference</h2>
          <div className="mt-4 space-y-2.5 text-xs">
            {API_ENDPOINTS.map(([ep, desc]) => (
              <div key={ep} className="rounded-lg border border-slate-800 bg-[#080B12] p-3">
                <Badge variant="cyan">{ep}</Badge>
                <p className="mt-1.5 text-[#94A3B8]">{desc}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
