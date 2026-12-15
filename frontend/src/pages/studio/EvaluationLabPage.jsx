import React from "react";
import EChartBox from "../../components/EChartBox";
import {
  Badge,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { useExperimentsQuery } from "../../lib/api";
import { formatPct, formatUsd } from "../../lib/utils";

export default function EvaluationLabPage() {
  const { data, isLoading } = useExperimentsQuery();
  const reports = data?.reports || {};
  const finalTest = reports.final_test_report;
  const evalVal = reports.eval_val;
  const bench = reports.benchmark_results;

  if (isLoading) {
    return <StateNotice type="loading" title="Loading Evaluation Reports..." />;
  }
  if (!finalTest && !evalVal) {
    return (
      <StateNotice
        type="empty"
        title="No Evaluation Reports Found"
        message="Run scripts/evaluate.py or scripts/final_experiment.py to generate reports."
      />
    );
  }

  const paretoData = Object.entries(finalTest?.systems || {}).map(([name, m]) => ({
    name,
    value: [m.mean_cost_usd, m.record_exact_match]
  }));

  const paretoOption = {
    backgroundColor: "transparent",
    tooltip: {
      trigger: "item",
      formatter: (p) =>
        `${p.data.name}<br/>Mean Cost: $${p.data.value[0]}<br/>Record EM: ${(p.data.value[1] * 100).toFixed(1)}%`
    },
    grid: { left: 55, right: 30, top: 30, bottom: 40 },
    xAxis: {
      type: "value",
      name: "Mean Cost (USD)",
      axisLabel: { color: "#94A3B8" },
      splitLine: { lineStyle: { color: "#1E293B" } }
    },
    yAxis: {
      type: "value",
      min: 0,
      max: 1,
      name: "Record EM",
      axisLabel: { color: "#94A3B8" },
      splitLine: { lineStyle: { color: "#1E293B" } }
    },
    series: [
      {
        type: "scatter",
        symbolSize: 14,
        data: paretoData,
        label: {
          show: true,
          position: "top",
          formatter: (p) => p.data.name,
          color: "#F1F5F9",
          fontSize: 11
        },
        itemStyle: { color: "#8B5CF6" }
      }
    ]
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 5 · Objective Benchmarks"
        title="Evaluation Laboratory"
        description="Frozen test system comparison, 95% group bootstrap CIs, quality-cost Pareto frontier, forgetting audit, and ablations."
      />

      {finalTest && (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="p-5 lg:col-span-6">
            <h2 className="font-display text-base font-semibold">
              Quality vs Cost Pareto Frontier (Test Split, n={finalTest.num_records})
            </h2>
            <div className="mt-2">
              <EChartBox option={paretoOption} height={270} />
            </div>
          </Card>

          <Card className="p-5 lg:col-span-6">
            <h2 className="font-display text-base font-semibold">Ablation Studies</h2>
            <div className="mt-4 space-y-2.5 font-mono text-xs">
              {Object.entries(finalTest.ablations || {}).map(([name, a]) => (
                <div
                  key={name}
                  className="flex items-center justify-between rounded-lg border border-slate-800 bg-[#080B12] px-3 py-2.5"
                >
                  <span className="text-[#F1F5F9]">{name}</span>
                  <div className="flex gap-3">
                    <span className="text-[#22D3EE]">EM={formatPct(a.record_exact_match)}</span>
                    <span className="text-[#94A3B8]">{formatUsd(a.mean_cost_usd)}</span>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {evalVal?.forgetting_audit && (
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">
              General Benchmark Forgetting Audit
            </h2>
            <Badge variant={evalVal.forgetting_audit.is_mock ? "amber" : "emerald"}>
              {evalVal.forgetting_audit.backend} (max drop: {evalVal.forgetting_audit.max_drop_pp} pp)
            </Badge>
          </div>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-[#94A3B8]">
                <tr>
                  <th className="py-2">Task</th>
                  <th className="py-2">Sample Size</th>
                  <th className="py-2">Base Acc</th>
                  <th className="py-2">Adapted Acc</th>
                  <th className="py-2">Drop (pp)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {Object.entries(evalVal.forgetting_audit.tasks || {}).map(([task, t]) => (
                  <tr key={task}>
                    <td className="py-2 text-[#F1F5F9]">{task}</td>
                    <td className="py-2">{t.sample_size}</td>
                    <td className="py-2">{formatPct(t.base_accuracy)}</td>
                    <td className="py-2">{formatPct(t.adapted_accuracy)}</td>
                    <td className="py-2 text-amber-300">{t.drop_pp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {bench?.variants && (
        <Card className="p-5">
          <h2 className="font-display text-base font-semibold">
            Concurrency Benchmarks (1, 4, 8, 16)
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-[#94A3B8]">
                <tr>
                  <th className="py-2">Variant</th>
                  <th className="py-2">Concurrency</th>
                  <th className="py-2">Req/s</th>
                  <th className="py-2">Tokens/s</th>
                  <th className="py-2">p95 (ms)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {bench.variants.flatMap((v) =>
                  v.levels.map((lvl) => (
                    <tr key={`${v.variant}-${lvl.concurrency}`}>
                      <td className="py-2 text-[#F1F5F9]">{v.variant}</td>
                      <td className="py-2">{lvl.concurrency}</td>
                      <td className="py-2 text-[#10B981]">{lvl.requests_per_sec}</td>
                      <td className="py-2 text-[#22D3EE]">{lvl.tokens_per_sec}</td>
                      <td className="py-2">{lvl.latency_p95_ms}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
