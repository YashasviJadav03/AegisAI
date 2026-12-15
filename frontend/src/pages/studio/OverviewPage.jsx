import React from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Circle,
  Cpu,
  FlaskConical,
  Play
} from "lucide-react";
import {
  Badge,
  Button,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import {
  useDatasetOverviewQuery,
  useExperimentsQuery,
  useMetricsSummaryQuery,
  useModelsQuery
} from "../../lib/api";
import { formatPct, formatUsd } from "../../lib/utils";

export default function OverviewPage() {
  const { data: modelsData, isLoading: modelsLoading } = useModelsQuery();
  const { data: metrics, isLoading: metricsLoading } = useMetricsSummaryQuery();
  const { data: experiments } = useExperimentsQuery();
  const { data: dataset } = useDatasetOverviewQuery();

  const reports = experiments?.reports || {};
  const reportCount = Object.keys(reports).length;
  const models = modelsData?.models || [];

  const checklist = [
    {
      label: "Dataset manifest generated & frozen",
      done: Boolean(dataset?.available),
      to: "/studio/datasets"
    },
    {
      label: "Validation & forgetting audit executed",
      done: Boolean(reports.eval_val),
      to: "/studio/evaluation"
    },
    {
      label: "Calibrated XGBoost router trained",
      done: Boolean(reports.router_eval_val),
      to: "/studio/routing"
    },
    {
      label: "Live inference telemetry recorded",
      done: (metrics?.total_requests || 0) > 0,
      to: "/studio/observability"
    }
  ];

  const modelMixEntries = Object.entries(metrics?.model_mix || {});

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Engineering Studio"
        title="Platform Overview"
        description="Live operational telemetry, registered model pool, and verified experiment artifacts."
        actions={
          <Link to="/studio/playground">
            <Button size="sm">
              <Play className="h-3.5 w-3.5" />
              <span>New Extraction</span>
            </Button>
          </Link>
        }
      />

      {/* Top KPI Cards (strictly from real API responses) */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#94A3B8]">
            <span>Registered Models</span>
            <Cpu className="h-4 w-4 text-[#8B5CF6]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#F1F5F9]">
            {modelsLoading ? "—" : models.length}
          </p>
          <p className="mt-1 text-[11px] text-[#64748B]">
            {models.filter((m) => m.healthy).length} healthy in active pool
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#94A3B8]">
            <span>Experiment Reports</span>
            <FlaskConical className="h-4 w-4 text-[#22D3EE]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#F1F5F9]">
            {reportCount}
          </p>
          <p className="mt-1 text-[11px] text-[#64748B]">
            Stored JSON artifacts in reports/
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#94A3B8]">
            <span>Inference Requests</span>
            <Activity className="h-4 w-4 text-[#10B981]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#F1F5F9]">
            {metricsLoading ? "—" : metrics?.total_requests ?? 0}
          </p>
          <p className="mt-1 text-[11px] text-[#64748B]">
            p95 latency: {metrics ? `${metrics.p95_latency_ms} ms` : "—"}
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#94A3B8]">
            <span>Estimated Cost & Failures</span>
            <AlertCircle className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#F1F5F9]">
            {metricsLoading ? "—" : formatUsd(metrics?.total_cost_usd)}
          </p>
          <p className="mt-1 text-[11px] text-[#64748B]">
            Schema failure rate: {metrics ? formatPct(metrics.schema_failure_rate) : "—"}
          </p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Onboarding Checklist */}
        <Card className="p-5 lg:col-span-5">
          <h2 className="font-display text-base font-semibold">Platform Readiness</h2>
          <p className="mt-1 text-xs text-[#94A3B8]">
            Verified pipeline milestones detected from backend artifacts.
          </p>
          <ul className="mt-4 space-y-2.5">
            {checklist.map((item) => (
              <li key={item.label}>
                <Link
                  to={item.to}
                  className="flex items-center justify-between rounded-lg border border-slate-800/80 bg-[#080B12] px-3 py-2.5 text-xs hover:border-slate-700"
                >
                  <span className="flex items-center gap-2.5">
                    {item.done ? (
                      <CheckCircle2 className="h-4 w-4 text-[#10B981]" />
                    ) : (
                      <Circle className="h-4 w-4 text-[#64748B]" />
                    )}
                    <span className={item.done ? "text-[#F1F5F9]" : "text-[#94A3B8]"}>
                      {item.label}
                    </span>
                  </span>
                  <span className="font-mono text-[10px] text-[#22D3EE]">Inspect →</span>
                </Link>
              </li>
            ))}
          </ul>
        </Card>

        {/* Model Distribution & Recent Artifacts */}
        <Card className="p-5 lg:col-span-7">
          <h2 className="font-display text-base font-semibold">
            Model Distribution & Stored Reports
          </h2>
          <div className="mt-4 space-y-4">
            {modelMixEntries.length > 0 ? (
              <div className="space-y-2">
                <p className="font-mono text-[11px] uppercase text-[#94A3B8]">
                  Live Request Routing Mix
                </p>
                {modelMixEntries.map(([modelName, count]) => {
                  const pct = Math.round(
                    (count / Math.max(1, metrics?.total_requests || 1)) * 100
                  );
                  return (
                    <div key={modelName} className="space-y-1">
                      <div className="flex justify-between font-mono text-xs">
                        <span>{modelName}</span>
                        <span className="text-[#94A3B8]">
                          {count} ({pct}%)
                        </span>
                      </div>
                      <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className="h-full rounded-full bg-[#8B5CF6]"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <StateNotice
                type="empty"
                title="No Live Requests Recorded Yet"
                message="Run an extraction in the Playground to populate live model distribution telemetry."
              />
            )}

            <div className="border-t border-slate-800/80 pt-4">
              <p className="font-mono text-[11px] uppercase text-[#94A3B8]">
                Available Experiment Artifacts
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {reportCount > 0 ? (
                  Object.keys(reports).map((key) => (
                    <Badge key={key} variant="cyan">
                      {key}.json
                    </Badge>
                  ))
                ) : (
                  <span className="text-xs text-[#64748B]">None detected</span>
                )}
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
