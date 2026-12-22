import React, { useState } from "react";
import Editor from "@monaco-editor/react";
import { CheckCircle2, Cpu, GitBranch, Play, ShieldAlert } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { SAMPLE_INVOICES, useExtractMutation } from "../../lib/api";
import { formatPct, formatUsd } from "../../lib/utils";
import { useStudioStore } from "../../store/useStudioStore";

export default function InferencePlaygroundPage() {
  const [selectedPreset, setSelectedPreset] = useState(SAMPLE_INVOICES[0]);
  const [text, setText] = useState(SAMPLE_INVOICES[0].text);
  const [qualityThreshold, setQualityThreshold] = useState(0.85);
  const [maxLatencyMs, setMaxLatencyMs] = useState(5000);
  const [maxCostUsd, setMaxCostUsd] = useState(0.05);
  const [policyMode, setPolicyMode] = useState("balanced");
  const [outputTab, setOutputTab] = useState("formatted");

  const addRecentRequestId = useStudioStore((s) => s.addRecentRequestId);
  const extractMutation = useExtractMutation();

  function handlePreset(preset) {
    setSelectedPreset(preset);
    setText(preset.text);
  }

  function handleRun(e) {
    e.preventDefault();
    extractMutation.mutate(
      {
        text,
        policy: {
          quality_threshold: Number(qualityThreshold),
          max_latency_ms: Number(maxLatencyMs),
          max_cost_usd: Number(maxCostUsd),
          policy_mode: policyMode
        }
      },
      {
        onSuccess: (data) => {
          if (data?.request_id) addRecentRequestId(data.request_id);
        }
      }
    );
  }

  const res = extractMutation.data;
  const routingDetails = res?.routing_details;

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Studio · Stage-by-Stage"
        title="Inference Playground"
        description="Configure optimization policy, inspect pre-inference routing probabilities, and verify structured output."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Stage 1: Input & Policy */}
        <Card className="p-5 lg:col-span-5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs uppercase text-[#22D3EE]">
              Stage 1 · Input & Policy
            </span>
            <Badge>{selectedPreset.complexity}</Badge>
          </div>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {SAMPLE_INVOICES.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => handlePreset(s)}
                className={`rounded-md border px-2 py-1 text-[11px] transition-colors ${
                  selectedPreset.id === s.id
                    ? "border-[#8B5CF6] bg-[#8B5CF6]/20 text-[#F1F5F9]"
                    : "border-slate-800 bg-[#080B12] text-[#94A3B8] hover:text-[#F1F5F9]"
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleRun} className="mt-4 space-y-4">
            <textarea
              rows={7}
              value={text}
              onChange={(e) => setText(e.target.value)}
              className="w-full rounded-lg border border-slate-800 bg-[#080B12] p-3 font-mono text-xs text-[#F1F5F9] focus:border-[#8B5CF6] focus:outline-none"
              placeholder="Paste fictional invoice text..."
            />

            <div className="space-y-3 rounded-lg border border-slate-800/80 bg-[#080B12] p-3">
              <div>
                <div className="flex justify-between text-xs">
                  <span className="text-[#94A3B8]">Quality Threshold</span>
                  <span className="font-mono text-[#F1F5F9]">{qualityThreshold}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={qualityThreshold}
                  onChange={(e) => setQualityThreshold(Number(e.target.value))}
                  className="mt-1 w-full accent-[#8B5CF6]"
                />
              </div>

              <div className="grid grid-cols-3 gap-2">
                <label className="text-xs text-[#94A3B8]">
                  Policy Mode
                  <select
                    value={policyMode}
                    onChange={(e) => setPolicyMode(e.target.value)}
                    className="mt-1 w-full rounded border border-slate-800 bg-[#111827] px-2 py-1.5 font-mono text-xs text-[#F1F5F9]"
                  >
                    <option value="balanced">balanced</option>
                    <option value="quality_first">quality_first</option>
                    <option value="latency_first">latency_first</option>
                    <option value="cost_first">cost_first</option>
                  </select>
                </label>
                <label className="text-xs text-[#94A3B8]">
                  Max Latency (ms)
                  <input
                    type="number"
                    min="50"
                    max="120000"
                    value={maxLatencyMs}
                    onChange={(e) => setMaxLatencyMs(Number(e.target.value))}
                    className="mt-1 w-full rounded border border-slate-800 bg-[#111827] px-2.5 py-1.5 font-mono text-xs text-[#F1F5F9]"
                  />
                </label>
                <label className="text-xs text-[#94A3B8]">
                  Max Cost (USD)
                  <input
                    type="number"
                    step="0.001"
                    min="0"
                    value={maxCostUsd}
                    onChange={(e) => setMaxCostUsd(Number(e.target.value))}
                    className="mt-1 w-full rounded border border-slate-800 bg-[#111827] px-2.5 py-1.5 font-mono text-xs text-[#F1F5F9]"
                  />
                </label>
              </div>
            </div>

            <Button type="submit" className="w-full" disabled={extractMutation.isPending}>
              <Play className="h-4 w-4" />
              <span>{extractMutation.isPending ? "Running Router..." : "Execute Routed Inference"}</span>
            </Button>
          </form>
        </Card>

        {/* Stage 2 & 3: Live Routing + Output */}
        <div className="space-y-6 lg:col-span-7">
          {/* Stage 2: Live Routing Visualization */}
          <Card className="p-5">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs uppercase text-[#22D3EE]">
                Stage 2 · Pre-Inference Routing Decision
              </span>
              {res && (
                <div className="flex items-center gap-2">
                  <Badge variant="violet">{res.model}</Badge>
                  {res.cache_hit && <Badge variant="cyan">Exact Cache Hit</Badge>}
                </div>
              )}
            </div>

            {extractMutation.isError && (
              <div className="mt-3">
                <StateNotice type="error" title="Error" message={extractMutation.error.message} />
              </div>
            )}

            {!res ? (
              <div className="mt-3">
                <StateNotice
                  type="empty"
                  title="Awaiting Request"
                  message="Run inference to inspect pre-inference features, candidate calibrated probabilities, and selection reason."
                />
              </div>
            ) : (
              <div className="mt-4 space-y-4">
                <div className="grid gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-800 bg-[#080B12] p-2.5">
                    <p className="text-[11px] text-[#94A3B8]">Route Reason</p>
                    <p className="mt-1 truncate font-mono text-xs text-[#F1F5F9]" title={res.route_reason}>
                      {res.route_reason}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-[#080B12] p-2.5">
                    <p className="text-[11px] text-[#94A3B8]">Latency</p>
                    <p className="mt-1 font-mono text-xs text-[#22D3EE]">{res.latency_ms} ms</p>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-[#080B12] p-2.5">
                    <p className="text-[11px] text-[#94A3B8]">Tokens (In / Out)</p>
                    <p className="mt-1 font-mono text-xs text-[#F1F5F9]">
                      {res.usage.input_tokens} / {res.usage.output_tokens}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-[#080B12] p-2.5">
                    <p className="text-[11px] text-[#94A3B8]">Est. Cost</p>
                    <p className="mt-1 font-mono text-xs text-[#10B981]">
                      {formatUsd(res.cost_estimate)}
                    </p>
                  </div>
                </div>

                {routingDetails?.candidate_scores?.length > 0 && (
                  <div className="space-y-2">
                    <p className="flex items-center gap-1.5 font-mono text-[11px] uppercase text-[#94A3B8]">
                      <GitBranch className="h-3.5 w-3.5 text-[#8B5CF6]" />
                      Candidate Calibrated Probabilities
                    </p>
                    {routingDetails.candidate_scores.map((c) => (
                      <div
                        key={c.name}
                        className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-[#080B12] px-3 py-2 text-xs"
                      >
                        <div className="flex items-center gap-2">
                          <Cpu className="h-3.5 w-3.5 text-[#94A3B8]" />
                          <span className="font-mono font-medium text-[#F1F5F9]">{c.name}</span>
                          {c.name === res.model && <Badge variant="emerald">Selected</Badge>}
                          {!c.within_budget && <Badge variant="rose">Over Budget</Badge>}
                        </div>
                        <div className="flex items-center gap-4 font-mono text-xs">
                          <span className="text-[#22D3EE]">
                            P={formatPct(c.calibrated_probability)}
                          </span>
                          <span className="text-[#94A3B8]">{formatUsd(c.estimated_cost_usd)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </Card>

          {/* Stage 3: Output & Validation */}
          {res && (
            <Card className="p-5">
              <div className="flex items-center justify-between border-b border-slate-800/80 pb-3">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs uppercase text-[#22D3EE]">
                    Stage 3 · Output & Validation
                  </span>
                  {res.status === "ok" ? (
                    <Badge variant="emerald">
                      <CheckCircle2 className="h-3 w-3" />
                      Schema Valid
                    </Badge>
                  ) : (
                    <Badge variant="amber">
                      <ShieldAlert className="h-3 w-3" />
                      {res.status}
                    </Badge>
                  )}
                </div>

                <div className="flex rounded-lg border border-slate-800 bg-[#080B12] p-0.5 text-xs">
                  <button
                    type="button"
                    onClick={() => setOutputTab("formatted")}
                    className={`rounded-md px-2.5 py-1 ${
                      outputTab === "formatted" ? "bg-[#8B5CF6] text-white" : "text-[#94A3B8]"
                    }`}
                  >
                    Formatted
                  </button>
                  <button
                    type="button"
                    onClick={() => setOutputTab("json")}
                    className={`rounded-md px-2.5 py-1 ${
                      outputTab === "json" ? "bg-[#8B5CF6] text-white" : "text-[#94A3B8]"
                    }`}
                  >
                    Raw JSON
                  </button>
                </div>
              </div>

              {outputTab === "formatted" && res.output ? (
                <div className="mt-4 space-y-3 text-xs">
                  <div className="grid gap-2 sm:grid-cols-3">
                    <div className="rounded border border-slate-800 bg-[#080B12] p-2.5">
                      <span className="text-[#94A3B8]">Invoice #</span>
                      <p className="mt-0.5 font-mono text-[#F1F5F9]">
                        {res.output.invoice_number || "null"}
                      </p>
                    </div>
                    <div className="rounded border border-slate-800 bg-[#080B12] p-2.5">
                      <span className="text-[#94A3B8]">Vendor</span>
                      <p className="mt-0.5 font-mono text-[#F1F5F9]">
                        {res.output.vendor_name || "null"}
                      </p>
                    </div>
                    <div className="rounded border border-slate-800 bg-[#080B12] p-2.5">
                      <span className="text-[#94A3B8]">Date / Currency</span>
                      <p className="mt-0.5 font-mono text-[#F1F5F9]">
                        {res.output.issue_date || "null"} · {res.output.currency || "null"}
                      </p>
                    </div>
                  </div>

                  {res.output.warnings?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {res.output.warnings.map((w) => (
                        <Badge key={w} variant="amber">
                          {w}
                        </Badge>
                      ))}
                    </div>
                  )}

                  <div className="grid gap-2 font-mono sm:grid-cols-3">
                    <div className="rounded border border-slate-800 bg-[#080B12] p-2.5">
                      Subtotal (minor): {res.output.subtotal_minor ?? "null"}
                    </div>
                    <div className="rounded border border-slate-800 bg-[#080B12] p-2.5">
                      Tax (minor): {res.output.tax_minor ?? "null"}
                    </div>
                    <div className="rounded border border-slate-800 bg-[#080B12] p-2.5 text-[#10B981]">
                      Total (minor): {res.output.total_minor ?? "null"}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="mt-4 overflow-hidden rounded-lg border border-slate-800">
                  <Editor
                    height="260px"
                    defaultLanguage="json"
                    theme="vs-dark"
                    value={JSON.stringify(res, null, 2)}
                    options={{ readOnly: true, minimap: { enabled: false }, fontSize: 12 }}
                  />
                </div>
              )}
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
