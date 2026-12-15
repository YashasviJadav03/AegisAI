import React, { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "motion/react";
import {
  ArrowRight,
  BookOpen,
  Cpu,
  GitBranch,
  Github,
  Layers,
  Play,
  ShieldCheck,
  Sparkles,
  Zap
} from "lucide-react";
import ArchitectureFlow from "../components/ArchitectureFlow";
import { Badge, Button, Card, StateNotice } from "../components/ui/Primitives";
import {
  SAMPLE_INVOICES,
  useExperimentsQuery,
  useExtractMutation,
  useHealthQuery
} from "../lib/api";
import { formatPct, formatUsd } from "../lib/utils";

const PILLARS = [
  {
    icon: Sparkles,
    title: "QLoRA Fine-Tuning & Audit",
    desc: "NF4 4-bit base quantization, assistant-only target token masking (-100 on prompt tokens), teacher response audit on training splits only, and MLflow lineage."
  },
  {
    icon: GitBranch,
    title: "Calibrated XGBoost Routing",
    desc: "10 strictly pre-inference features feed an isotonic-calibrated XGBoost classifier to pick the lowest-cost model meeting quality, latency, and budget constraints."
  },
  {
    icon: Cpu,
    title: "Evaluation & Forgetting Gate",
    desc: "Group-aware 95% bootstrap CIs, line-item F1, missing-field hallucination rate, challenge slices, and GSM8K/MMLU forgetting audits before registry promotion."
  },
  {
    icon: ShieldCheck,
    title: "Validation, Safety & vLLM",
    desc: "Strict Pydantic v2 + minor-unit arithmetic checks, bounded 1x fallback, exact normalized caching, prompt-injection framing, and OpenAI-compatible vLLM serving."
  }
];

const STACK = [
  "Python 3.11",
  "PyTorch & PEFT",
  "TRL & bitsandbytes",
  "XGBoost & scikit-learn",
  "MLflow",
  "FastAPI & Pydantic v2",
  "PostgreSQL & SQLAlchemy",
  "vLLM",
  "React & Vite",
  "Tailwind CSS"
];

export default function LandingPage() {
  const { data: health, isError: healthErr } = useHealthQuery();
  const { data: experiments } = useExperimentsQuery();
  const extractMutation = useExtractMutation();
  const [selectedSample, setSelectedSample] = useState(SAMPLE_INVOICES[0]);
  const [demoText, setDemoText] = useState(SAMPLE_INVOICES[0].text);

  const finalReport = experiments?.reports?.final_test_report;
  const evalVal = experiments?.reports?.eval_val;

  function handleSelectSample(sample) {
    setSelectedSample(sample);
    setDemoText(sample.text);
  }

  function handleRunDemo(e) {
    e.preventDefault();
    extractMutation.mutate({
      text: demoText,
      policy: { quality_threshold: 0.85, max_latency_ms: 5000, max_cost_usd: 0.05 }
    });
  }

  return (
    <div className="min-h-screen bg-[#080B12] text-[#F1F5F9]">
      {/* Public Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#080B12]/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#8B5CF6]/50 bg-[#8B5CF6]/20 font-display text-sm font-bold text-[#C4B5FD]">
              A
            </div>
            <span className="font-display text-lg font-semibold">AegisAI</span>
            {health?.mock_mode && <Badge variant="amber">Mock Mode</Badge>}
          </div>

          <nav className="hidden items-center gap-6 text-sm text-[#94A3B8] md:flex">
            <a href="#architecture" className="hover:text-[#F1F5F9]">
              Architecture
            </a>
            <a href="#methodology" className="hover:text-[#F1F5F9]">
              Methodology
            </a>
            <a href="#demo" className="hover:text-[#F1F5F9]">
              Live Demo
            </a>
            <a href="#benchmarks" className="hover:text-[#F1F5F9]">
              Benchmarks
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <a
              href="https://github.com/YashasviJadav03/AegisAI"
              target="_blank"
              rel="noreferrer"
              className="hidden items-center gap-1.5 rounded-lg border border-slate-800 bg-[#111827] px-3 py-1.5 text-xs font-medium text-[#94A3B8] hover:text-[#F1F5F9] sm:inline-flex"
            >
              <Github className="h-3.5 w-3.5" />
              <span>GitHub</span>
            </a>
            <Link to="/studio/docs">
              <Button variant="secondary" size="sm">
                <BookOpen className="h-3.5 w-3.5" />
                <span>Docs</span>
              </Button>
            </Link>
            <Link to="/studio">
              <Button size="sm">
                <span>Launch Studio</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-800/80 bg-grid-subtle">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-20">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="max-w-3xl"
          >
            <Badge variant="cyan">
              <Zap className="h-3 w-3" />
              Adaptive LLM Training · Routing · Inference Optimization
            </Badge>
            <h1 className="mt-5 font-display text-4xl font-bold tracking-tight text-[#F1F5F9] sm:text-5xl lg:text-6xl">
              Intelligence,{" "}
              <span className="bg-gradient-to-r from-[#8B5CF6] to-[#22D3EE] bg-clip-text text-transparent">
                Optimized.
              </span>
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-relaxed text-[#94A3B8] sm:text-lg">
              AegisAI is an end-to-end ML engineering platform that trains domain-specialized
              small models with QLoRA, calibrates an XGBoost router on pre-inference signals,
              enforces strict schema and arithmetic validation, and routes every request for
              the optimal quality-cost-latency trade-off.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <a href="#demo">
                <Button size="lg">
                  <Play className="h-4 w-4" />
                  <span>Try AegisAI</span>
                </Button>
              </a>
              <Link to="/studio">
                <Button variant="secondary" size="lg">
                  <Layers className="h-4 w-4" />
                  <span>Launch Engineering Studio</span>
                </Button>
              </Link>
            </div>
          </motion.div>

          {/* Interactive Architecture Preview */}
          <div id="architecture" className="mt-12">
            <div className="mb-3 flex items-center justify-between">
              <span className="font-mono text-xs uppercase tracking-widest text-[#94A3B8]">
                Interactive Routing & Validation Pipeline
              </span>
              <span className="font-mono text-xs text-[#22D3EE]">
                Zero Post-Inference Leakage · Bounded 1x Fallback
              </span>
            </div>
            <ArchitectureFlow height={310} />
          </div>
        </div>
      </section>

      {/* Problem & Solution */}
      <section className="border-b border-slate-800/80 py-14">
        <div className="mx-auto grid max-w-7xl gap-6 px-4 sm:px-6 md:grid-cols-2">
          <Card className="p-6">
            <p className="font-mono text-xs uppercase tracking-widest text-amber-400">
              The Problem
            </p>
            <h2 className="mt-2 font-display text-xl font-semibold">
              Frontier-only inference wastes budget; unguarded small models silently fail
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[#94A3B8]">
              Sending every structured extraction request to a large teacher API inflates
              latency and token cost. Conversely, naive small-model deployment suffers from
              malformed JSON, missing-field hallucinations, and arithmetic contradictions.
            </p>
          </Card>
          <Card className="p-6 border-[#8B5CF6]/30">
            <p className="font-mono text-xs uppercase tracking-widest text-[#10B981]">
              The AegisAI Solution
            </p>
            <h2 className="mt-2 font-display text-xl font-semibold">
              Task-specialized small models + calibrated routing + deterministic gates
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[#94A3B8]">
              AegisAI predicts per-candidate acceptability before inference using calibrated
              XGBoost probabilities, selects the cheapest model meeting your policy threshold,
              and verifies every output against Pydantic v2 and minor-unit math invariants.
            </p>
          </Card>
        </div>
      </section>

      {/* 4-Pillar Technical Methodology */}
      <section id="methodology" className="border-b border-slate-800/80 py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <p className="font-mono text-xs uppercase tracking-widest text-[#22D3EE]">
            Methodology
          </p>
          <h2 className="mt-1 font-display text-2xl font-semibold">
            Built for Objective ML Verification
          </h2>
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {PILLARS.map((p) => {
              const Icon = p.icon;
              return (
                <Card key={p.title} className="p-5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#8B5CF6]/15 text-[#C4B5FD]">
                    <Icon className="h-4 w-4" />
                  </div>
                  <h3 className="mt-4 font-display text-base font-semibold">{p.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-[#94A3B8]">{p.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Live Demonstration */}
      <section id="demo" className="border-b border-slate-800/80 py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="font-mono text-xs uppercase tracking-widest text-[#22D3EE]">
                Live API Demonstration
              </p>
              <h2 className="mt-1 font-display text-2xl font-semibold">
                Test Real Routed Extraction
              </h2>
            </div>
            <Link to="/studio/playground" className="text-xs font-medium text-[#22D3EE] hover:underline">
              Open full 3-stage Playground in Studio →
            </Link>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-12">
            <Card className="p-5 lg:col-span-6">
              <div className="flex flex-wrap gap-2">
                {SAMPLE_INVOICES.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => handleSelectSample(s)}
                    className={`rounded-lg border px-2.5 py-1 text-xs transition-colors ${
                      selectedSample.id === s.id
                        ? "border-[#8B5CF6] bg-[#8B5CF6]/20 text-[#F1F5F9]"
                        : "border-slate-800 bg-[#080B12] text-[#94A3B8] hover:text-[#F1F5F9]"
                    }`}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
              <p className="mt-3 text-xs text-[#94A3B8]">{selectedSample.description}</p>
              <form onSubmit={handleRunDemo} className="mt-3 space-y-3">
                <textarea
                  rows={5}
                  value={demoText}
                  onChange={(e) => setDemoText(e.target.value)}
                  className="w-full rounded-lg border border-slate-800 bg-[#080B12] p-3 font-mono text-xs text-[#F1F5F9] focus:border-[#8B5CF6] focus:outline-none"
                />
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] text-[#64748B]">
                    POST /v1/extract · Fictional sample data
                  </span>
                  <Button type="submit" disabled={extractMutation.isPending}>
                    <Play className="h-3.5 w-3.5" />
                    <span>{extractMutation.isPending ? "Routing..." : "Run Extraction"}</span>
                  </Button>
                </div>
              </form>
            </Card>

            <Card className="p-5 lg:col-span-6">
              <div className="mb-3 flex items-center justify-between">
                <span className="font-mono text-xs uppercase text-[#94A3B8]">
                  Backend Response
                </span>
                {extractMutation.data && (
                  <div className="flex items-center gap-2">
                    <Badge variant="violet">{extractMutation.data.model}</Badge>
                    <Badge variant={extractMutation.data.is_mock ? "amber" : "emerald"}>
                      {extractMutation.data.is_mock ? "Mock" : "Deterministic"}
                    </Badge>
                  </div>
                )}
              </div>
              {healthErr && (
                <StateNotice
                  type="disconnected"
                  title="Backend Unreachable"
                  message="Start FastAPI locally or wait for Render free tier to wake up."
                />
              )}
              {extractMutation.isError && (
                <StateNotice
                  type="error"
                  title="Extraction Failed"
                  message={extractMutation.error.message}
                />
              )}
              {extractMutation.data ? (
                <pre className="max-h-72 overflow-auto rounded-lg border border-slate-800 bg-[#080B12] p-3 font-mono text-xs text-[#F1F5F9]">
                  {JSON.stringify(extractMutation.data, null, 2)}
                </pre>
              ) : (
                !extractMutation.isError && (
                  <StateNotice
                    type="empty"
                    title="Ready for Inference"
                    message="Select a fictional invoice preset and click Run Extraction to inspect live routing, validation, latency, and cost."
                  />
                )
              )}
            </Card>
          </div>
        </div>
      </section>

      {/* Actual Benchmark Results */}
      <section id="benchmarks" className="border-b border-slate-800/80 py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="font-mono text-xs uppercase tracking-widest text-[#22D3EE]">
                Measured Results
              </p>
              <h2 className="mt-1 font-display text-2xl font-semibold">
                {finalReport
                  ? `Frozen Test Evaluation (${finalReport.num_records} records)`
                  : evalVal
                    ? `Validation Evaluation (${evalVal.num_records} records)`
                    : "Evaluation Benchmarks"}
              </h2>
            </div>
            <Link to="/studio/evaluation" className="text-xs font-medium text-[#22D3EE] hover:underline">
              Explore Pareto frontier & ablations →
            </Link>
          </div>

          <div className="mt-6">
            {finalReport?.systems ? (
              <Card className="overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-[#0B101B] font-mono text-[11px] uppercase text-[#94A3B8]">
                      <tr>
                        <th className="px-4 py-3">System</th>
                        <th className="px-4 py-3">Schema Validity</th>
                        <th className="px-4 py-3">Record EM (95% CI)</th>
                        <th className="px-4 py-3">Line Item F1</th>
                        <th className="px-4 py-3">Mean Cost</th>
                        <th className="px-4 py-3">p95 Latency</th>
                        <th className="px-4 py-3">Mode</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70 font-mono">
                      {Object.entries(finalReport.systems).map(([name, m]) => (
                        <tr key={name} className="hover:bg-slate-800/30">
                          <td className="px-4 py-3 font-medium text-[#F1F5F9]">{name}</td>
                          <td className="px-4 py-3 text-[#10B981]">
                            {formatPct(m.schema_validity)}
                          </td>
                          <td className="px-4 py-3 text-[#F1F5F9]">
                            {formatPct(m.record_exact_match)}{" "}
                            <span className="text-[#64748B]">
                              [{formatPct(m.record_em_ci95?.[0])}, {formatPct(m.record_em_ci95?.[1])}]
                            </span>
                          </td>
                          <td className="px-4 py-3">{formatPct(m.line_item_f1)}</td>
                          <td className="px-4 py-3">{formatUsd(m.mean_cost_usd)}</td>
                          <td className="px-4 py-3">{m.latency_p95_ms} ms</td>
                          <td className="px-4 py-3">
                            <Badge variant={m.is_mock_pool ? "amber" : "emerald"}>
                              {m.is_mock_pool ? "Mock Pool" : "Deterministic"}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            ) : evalVal?.models ? (
              <Card className="overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-[#0B101B] font-mono text-[11px] uppercase text-[#94A3B8]">
                      <tr>
                        <th className="px-4 py-3">Model</th>
                        <th className="px-4 py-3">Schema Validity</th>
                        <th className="px-4 py-3">Record EM</th>
                        <th className="px-4 py-3">Line Item F1</th>
                        <th className="px-4 py-3">p95 Latency</th>
                        <th className="px-4 py-3">Mode</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70 font-mono">
                      {Object.entries(evalVal.models).map(([name, entry]) => (
                        <tr key={name} className="hover:bg-slate-800/30">
                          <td className="px-4 py-3 font-medium text-[#F1F5F9]">{name}</td>
                          <td className="px-4 py-3 text-[#10B981]">
                            {formatPct(entry.metrics.overall.schema_validity)}
                          </td>
                          <td className="px-4 py-3">
                            {formatPct(entry.metrics.overall.record_exact_match)}
                          </td>
                          <td className="px-4 py-3">
                            {formatPct(entry.metrics.overall.line_item_f1)}
                          </td>
                          <td className="px-4 py-3">
                            {entry.metrics.overall.latency_ms.p95} ms
                          </td>
                          <td className="px-4 py-3">
                            <Badge variant={entry.is_mock ? "amber" : "emerald"}>
                              {entry.is_mock ? "Mock" : "Deterministic"}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            ) : (
              <StateNotice
                type="empty"
                title="Benchmarks Not Measured"
                message="Stored evaluation reports from /v1/experiments will appear here automatically when available."
              />
            )}
          </div>
        </div>
      </section>

      {/* Engineering Stack & Footer */}
      <footer className="py-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <p className="font-mono text-xs uppercase tracking-widest text-[#94A3B8]">
            Engineering Stack
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            {STACK.map((tech) => (
              <Badge key={tech}>{tech}</Badge>
            ))}
          </div>
          <div className="mt-8 flex flex-col items-start justify-between gap-4 border-t border-slate-800/80 pt-6 text-xs text-[#64748B] sm:flex-row sm:items-center">
            <p>AegisAI · Adaptive LLM Training, Routing & Inference Optimization Platform</p>
            <div className="flex items-center gap-4">
              <a
                href="https://github.com/YashasviJadav03/AegisAI"
                target="_blank"
                rel="noreferrer"
                className="hover:text-[#F1F5F9]"
              >
                GitHub Repository
              </a>
              <Link to="/studio/docs" className="hover:text-[#F1F5F9]">
                Documentation
              </Link>
              <Link to="/studio" className="text-[#22D3EE] hover:underline">
                Open Studio
              </Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
