import React from "react";
import { Layers, ShieldAlert, ShieldCheck } from "lucide-react";
import {
  Badge,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { useRegistryQuery } from "../../lib/api";

export default function ModelRegistryPage() {
  const { data, isLoading, isError, error } = useRegistryQuery();

  if (isLoading) {
    return <StateNotice type="loading" title="Loading Model Registry..." />;
  }
  if (isError) {
    return <StateNotice type="error" title="Registry Error" message={error.message} />;
  }

  const candidates = data?.active_candidates || [];
  const promo = data?.promotion;
  const qlora = data?.qlora_config;

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 3 · Lineage & Governance"
        title="Model Registry"
        description="Registered serving candidates, QLoRA adapter specifications, release gate decisions, and model card."
      />

      <div className="grid gap-4 md:grid-cols-3">
        {candidates.map((c) => (
          <Card key={c.name} className="p-4">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 font-mono text-sm font-semibold">
                <Layers className="h-4 w-4 text-[#8B5CF6]" />
                {c.name}
              </span>
              <Badge variant={c.healthy ? "emerald" : "rose"}>
                {c.healthy ? "Healthy" : "Unavailable"}
              </Badge>
            </div>
            <p className="mt-2 font-mono text-xs text-[#94A3B8]">
              {c.model_id} · rev `{c.model_revision}`
            </p>
            <div className="mt-3 flex justify-between font-mono text-[11px] text-[#64748B]">
              <span>Base latency: {c.base_latency_ms} ms</span>
              <span>In: ${c.cost_per_1k_input_tokens}/1k</span>
            </div>
          </Card>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="p-5 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">Release Promotion Gate</h2>
            {promo && (
              <Badge variant={promo.promoted ? "emerald" : "rose"}>
                {promo.promoted ? (
                  <ShieldCheck className="h-3 w-3" />
                ) : (
                  <ShieldAlert className="h-3 w-3" />
                )}
                {promo.status}
              </Badge>
            )}
          </div>
          {promo ? (
            <div className="mt-4 space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2 font-mono">
                <div className="rounded bg-[#080B12] p-2.5">
                  Schema Validity: {promo.checks.schema_validity}
                </div>
                <div className="rounded bg-[#080B12] p-2.5">
                  EM Delta: {promo.checks.record_em_improvement_pp} pp
                </div>
                <div className="rounded bg-[#080B12] p-2.5">
                  Forgetting Max Drop: {promo.checks.general_max_drop_pp} pp
                </div>
                <div className="rounded bg-[#080B12] p-2.5">
                  Artifacts Complete: {String(promo.checks.artifacts_complete)}
                </div>
              </div>
              {promo.blocked_reasons?.length > 0 && (
                <div className="space-y-1 rounded-lg border border-rose-500/30 bg-rose-500/10 p-3">
                  <p className="font-mono text-[11px] uppercase text-rose-300">
                    Blocked Reasons
                  </p>
                  {promo.blocked_reasons.map((r) => (
                    <p key={r} className="text-xs text-rose-200">
                      • {r}
                    </p>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <StateNotice type="empty" title="No Promotion Report" />
          )}
        </Card>

        <Card className="p-5 lg:col-span-6">
          <h2 className="font-display text-base font-semibold">QLoRA Training Spec</h2>
          {qlora ? (
            <pre className="mt-3 max-h-64 overflow-auto rounded-lg border border-slate-800 bg-[#080B12] p-3 font-mono text-xs text-[#F1F5F9]">
              {JSON.stringify(qlora, null, 2)}
            </pre>
          ) : (
            <StateNotice type="empty" title="No QLoRA Config Found" />
          )}
        </Card>
      </div>

      {data?.model_card && (
        <Card className="p-5">
          <h2 className="font-display text-base font-semibold">Model Card</h2>
          <pre className="mt-3 whitespace-pre-wrap rounded-lg border border-slate-800 bg-[#080B12] p-4 font-mono text-xs leading-relaxed text-[#94A3B8]">
            {data.model_card}
          </pre>
        </Card>
      )}
    </div>
  );
}
