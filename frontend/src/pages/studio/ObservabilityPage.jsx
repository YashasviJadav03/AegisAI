import React, { useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import {
  useMetricsSummaryQuery,
  useRequestsListQuery,
  useRequestTraceQuery
} from "../../lib/api";
import { formatPct, formatUsd } from "../../lib/utils";

export default function ObservabilityPage() {
  const [modelFilter, setModelFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedId, setSelectedId] = useState("");

  const { data: summary } = useMetricsSummaryQuery();
  const { data: reqsData, isLoading, refetch } = useRequestsListQuery(
    modelFilter,
    statusFilter
  );
  const { data: trace } = useRequestTraceQuery(selectedId);

  const requests = reqsData?.requests || [];

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 6 · Telemetry & Traces"
        title="Inference Observability"
        description="Redacted request-level traces, latency p95, schema failure rates, and per-attempt routing telemetry."
        actions={
          <Button variant="secondary" size="sm" onClick={() => refetch()}>
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </Button>
        }
      />

      <div className="grid gap-4 sm:grid-cols-4">
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Total Requests</p>
          <p className="mt-1 font-mono text-xl font-semibold">
            {summary?.total_requests ?? 0}
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">p95 Latency</p>
          <p className="mt-1 font-mono text-xl font-semibold text-[#22D3EE]">
            {summary?.p95_latency_ms ?? 0} ms
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Schema Failure Rate</p>
          <p className="mt-1 font-mono text-xl font-semibold text-amber-300">
            {formatPct(summary?.schema_failure_rate ?? 0)}
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Abstained</p>
          <p className="mt-1 font-mono text-xl font-semibold">
            {summary?.abstained_count ?? 0}
          </p>
        </Card>
      </div>

      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
          <h2 className="flex items-center gap-2 font-display text-base font-semibold">
            <Activity className="h-4 w-4 text-[#8B5CF6]" />
            Recent Redacted Requests
          </h2>
          <div className="flex flex-wrap gap-2">
            <input
              value={modelFilter}
              onChange={(e) => setModelFilter(e.target.value)}
              placeholder="Filter by model..."
              className="rounded-md border border-slate-800 bg-[#080B12] px-2.5 py-1 text-xs text-[#F1F5F9]"
            />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-md border border-slate-800 bg-[#080B12] px-2.5 py-1 text-xs text-[#F1F5F9]"
            >
              <option value="">All statuses</option>
              <option value="ok">ok</option>
              <option value="abstained">abstained</option>
              <option value="invalid">invalid</option>
            </select>
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          {isLoading ? (
            <StateNotice type="loading" title="Loading request telemetry..." />
          ) : requests.length === 0 ? (
            <StateNotice
              type="empty"
              title="No Requests Recorded"
              message="Execute a request in the Inference Playground to see redacted traces here."
            />
          ) : (
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-[#94A3B8]">
                <tr>
                  <th className="py-2">Request ID</th>
                  <th className="py-2">Model</th>
                  <th className="py-2">Status</th>
                  <th className="py-2">Latency</th>
                  <th className="py-2">Cost</th>
                  <th className="py-2">Route Reason</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {requests.map((r) => (
                  <tr
                    key={r.request_id}
                    onClick={() => setSelectedId(r.request_id)}
                    className="cursor-pointer hover:bg-slate-800/40"
                  >
                    <td className="py-2 text-[#22D3EE]">{r.request_id}</td>
                    <td className="py-2 text-[#F1F5F9]">{r.selected_model}</td>
                    <td className="py-2">
                      <Badge variant={r.status === "ok" ? "emerald" : "amber"}>
                        {r.status}
                      </Badge>
                    </td>
                    <td className="py-2">{r.latency_ms} ms</td>
                    <td className="py-2">{formatUsd(r.cost_usd)}</td>
                    <td className="py-2 text-[#94A3B8]">{r.route_reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Card>

      {trace && (
        <Card className="p-5">
          <h3 className="font-display text-sm font-semibold">
            Redacted Trace · {trace.request_id}
          </h3>
          <pre className="mt-3 max-h-72 overflow-auto rounded-lg border border-slate-800 bg-[#080B12] p-3 font-mono text-xs text-[#F1F5F9]">
            {JSON.stringify(trace, null, 2)}
          </pre>
        </Card>
      )}
    </div>
  );
}
