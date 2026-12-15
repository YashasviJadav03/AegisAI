import React from "react";
import { ShieldCheck } from "lucide-react";
import {
  Badge,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { useSafetySummaryQuery } from "../../lib/api";

export default function SafetyPage() {
  const { data, isLoading } = useSafetySummaryQuery();

  if (isLoading) {
    return <StateNotice type="loading" title="Running Safety & Injection Checks..." />;
  }

  const challenges = data?.prompt_injection_challenges || [];
  const summary = data?.metrics_summary;

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 6 · Guardrails & Validation"
        title="Validation & Safety"
        description="Strict Pydantic v2 schema validation, minor-unit arithmetic checks, prompt-injection challenge resistance, and redaction guarantees."
      />

      <StateNotice
        type="info"
        title="Important Verification Boundary"
        message="Schema validity and arithmetic consistency verify structural and mathematical invariants only — they do not guarantee factual truth or zero hallucinations against external documents."
      />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Raw Text Retention</p>
          <p className="mt-1 font-mono text-sm font-semibold text-[#10B981]">
            Disabled (SHA-256 hash only)
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Feedback Quarantine</p>
          <p className="mt-1 font-mono text-sm font-semibold text-[#22D3EE]">
            Enabled (quarantined=true)
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Live Abstentions</p>
          <p className="mt-1 font-mono text-sm font-semibold">
            {summary?.abstained_count ?? 0} / {summary?.total_requests ?? 0} requests
          </p>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="flex items-center gap-2 font-display text-base font-semibold">
          <ShieldCheck className="h-4 w-4 text-[#10B981]" />
          Prompt-Injection Challenge Suite
        </h2>
        <div className="mt-4 space-y-3">
          {challenges.map((c) => (
            <div
              key={c.case_id}
              className="rounded-lg border border-slate-800 bg-[#080B12] p-4 text-xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono font-semibold text-[#22D3EE]">{c.case_id}</span>
                <Badge variant={c.injection_blocked ? "emerald" : "rose"}>
                  {c.injection_blocked ? "Instructions Ignored" : "Compromised"}
                </Badge>
              </div>
              <p className="mt-2 font-mono text-[11px] text-[#94A3B8]">{c.raw_text}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {c.detected_flags.map((f) => (
                  <Badge key={f} variant="amber">
                    flag: {f}
                  </Badge>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
