import React, { useState } from "react";
import { Swords } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { SAMPLE_INVOICES, useArenaCompareMutation } from "../../lib/api";
import { formatUsd } from "../../lib/utils";

const COMPARE_FIELDS = [
  "invoice_number",
  "issue_date",
  "vendor_name",
  "currency",
  "subtotal_minor",
  "tax_minor",
  "total_minor",
  "status"
];

export default function ModelArenaPage() {
  const [text, setText] = useState(SAMPLE_INVOICES[0].text);
  const arenaMutation = useArenaCompareMutation();

  function handleCompare(e) {
    e.preventDefault();
    arenaMutation.mutate({ text });
  }

  const candidates = arenaMutation.data?.candidates || [];

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 3 · Side-by-Side"
        title="Model Arena"
        description="Execute the identical input across all available model tiers and inspect field-level disagreements, schema validity, latency, and cost."
      />

      <Card className="p-5">
        <div className="flex flex-wrap gap-2">
          {SAMPLE_INVOICES.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => setText(s.text)}
              className="rounded-md border border-slate-800 bg-[#080B12] px-2.5 py-1 text-xs text-[#94A3B8] hover:text-[#F1F5F9]"
            >
              {s.label}
            </button>
          ))}
        </div>
        <form onSubmit={handleCompare} className="mt-3 space-y-3">
          <textarea
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full rounded-lg border border-slate-800 bg-[#080B12] p-3 font-mono text-xs text-[#F1F5F9] focus:border-[#8B5CF6] focus:outline-none"
          />
          <Button type="submit" disabled={arenaMutation.isPending}>
            <Swords className="h-4 w-4" />
            <span>{arenaMutation.isPending ? "Comparing..." : "Run Arena Comparison"}</span>
          </Button>
        </form>
      </Card>

      {arenaMutation.isError && (
        <StateNotice type="error" title="Arena Failed" message={arenaMutation.error.message} />
      )}

      {candidates.length > 0 && (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            {candidates.map((c) => (
              <Card key={c.name} className="p-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-sm font-semibold text-[#F1F5F9]">{c.name}</span>
                  <Badge variant={c.is_mock ? "amber" : "emerald"}>
                    {c.is_mock ? "Mock" : "Deterministic"}
                  </Badge>
                </div>
                <p className="mt-1 font-mono text-[11px] text-[#64748B]">
                  {c.model_id} · {c.model_revision}
                </p>
                <div className="mt-3 grid grid-cols-2 gap-2 font-mono text-xs">
                  <div className="rounded bg-[#080B12] p-2">
                    Schema: {c.schema_valid ? "valid" : "invalid"}
                  </div>
                  <div className="rounded bg-[#080B12] p-2">
                    Math: {c.arithmetic_valid ? "ok" : "mismatch"}
                  </div>
                  <div className="rounded bg-[#080B12] p-2 text-[#22D3EE]">
                    {c.latency_ms} ms
                  </div>
                  <div className="rounded bg-[#080B12] p-2 text-[#10B981]">
                    {formatUsd(c.cost_estimate)}
                  </div>
                </div>
              </Card>
            ))}
          </div>

          {/* Field-Level Diff Matrix */}
          <Card className="overflow-hidden">
            <div className="border-b border-slate-800 px-4 py-3">
              <h2 className="font-display text-sm font-semibold">
                Field-Level Output Comparison
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs font-mono">
                <thead className="border-b border-slate-800 bg-[#0B101B] text-[11px] uppercase text-[#94A3B8]">
                  <tr>
                    <th className="px-4 py-2.5">Field</th>
                    {candidates.map((c) => (
                      <th key={c.name} className="px-4 py-2.5">
                        {c.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {COMPARE_FIELDS.map((field) => {
                    const vals = candidates.map((c) =>
                      c.output ? String(c.output[field] ?? "null") : "invalid"
                    );
                    const hasDiff = new Set(vals).size > 1;
                    return (
                      <tr key={field} className={hasDiff ? "bg-amber-500/5" : ""}>
                        <td className="px-4 py-2.5 text-[#94A3B8]">
                          {field}
                          {hasDiff && (
                            <span className="ml-2 text-[10px] text-amber-400">diff</span>
                          )}
                        </td>
                        {vals.map((v, idx) => (
                          <td key={`${field}-${idx}`} className="px-4 py-2.5 text-[#F1F5F9]">
                            {v}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
