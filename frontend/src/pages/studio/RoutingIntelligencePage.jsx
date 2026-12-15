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

const PRE_INFERENCE_FEATURES = [
  "char_length",
  "estimated_tokens",
  "line_count",
  "numeric_field_count",
  "missing_field_cue",
  "layout_complexity",
  "non_ascii_ratio",
  "currency_mentions",
  "discount_cue",
  "model_idx"
];

export default function RoutingIntelligencePage() {
  const { data, isLoading } = useExperimentsQuery();
  const routerReport = data?.reports?.router_eval_val;

  if (isLoading) {
    return <StateNotice type="loading" title="Loading Router Evaluation..." />;
  }
  if (!routerReport) {
    return (
      <StateNotice
        type="empty"
        title="No Router Report Found"
        message="Run scripts/train_router.py to generate router_eval_val.json."
      />
    );
  }

  const calBins = routerReport.classifier_comparison?.xgboost_calibrated?.reliability_bins || [];
  const calOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    grid: { left: 45, right: 20, top: 30, bottom: 35 },
    xAxis: {
      type: "value",
      min: 0,
      max: 1,
      name: "Predicted Prob",
      axisLabel: { color: "#94A3B8" }
    },
    yAxis: {
      type: "value",
      min: 0,
      max: 1,
      name: "Observed Freq",
      axisLabel: { color: "#94A3B8" },
      splitLine: { lineStyle: { color: "#1E293B" } }
    },
    series: [
      {
        name: "Ideal",
        type: "line",
        data: [
          [0, 0],
          [1, 1]
        ],
        lineStyle: { type: "dashed", color: "#64748B" },
        symbol: "none"
      },
      {
        name: "XGBoost Calibrated",
        type: "line",
        data: calBins.map((b) => [b.pred, b.true]),
        itemStyle: { color: "#22D3EE" },
        symbolSize: 8
      }
    ]
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 5 · Learned Routing"
        title="Routing Intelligence"
        description="Leakage-free pre-inference features, isotonic probability calibration, and static baseline policy comparisons."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="p-5 lg:col-span-6">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">Classifier Comparison</h2>
            <Badge variant="cyan">Tuned Threshold: {routerReport.tuned_threshold}</Badge>
          </div>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-slate-800 text-[11px] uppercase text-[#94A3B8]">
                <tr>
                  <th className="py-2">Model</th>
                  <th className="py-2">Brier ↓</th>
                  <th className="py-2">AUROC ↑</th>
                  <th className="py-2">Precision</th>
                  <th className="py-2">Recall</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {Object.entries(routerReport.classifier_comparison || {}).map(([name, m]) => (
                  <tr key={name}>
                    <td className="py-2 text-[#F1F5F9]">{name}</td>
                    <td className="py-2 text-[#10B981]">{m.brier_score}</td>
                    <td className="py-2 text-[#22D3EE]">{m.auroc}</td>
                    <td className="py-2">{m.precision}</td>
                    <td className="py-2">{m.recall}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="p-5 lg:col-span-6">
          <h2 className="font-display text-base font-semibold">
            Isotonic Calibration Reliability Curve
          </h2>
          <div className="mt-2">
            <EChartBox option={calOption} height={240} />
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="font-display text-base font-semibold">
          Validation Policy Comparison (vs Static Baselines)
        </h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="border-b border-slate-800 text-[11px] uppercase text-[#94A3B8]">
              <tr>
                <th className="py-2">Policy</th>
                <th className="py-2">Schema Validity</th>
                <th className="py-2">Record EM</th>
                <th className="py-2">Mean Cost</th>
                <th className="py-2">Mean Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {Object.entries(routerReport.policy_comparison_val || {}).map(([name, p]) => (
                <tr key={name}>
                  <td className="py-2 text-[#F1F5F9]">{name}</td>
                  <td className="py-2">{formatPct(p.schema_validity)}</td>
                  <td className="py-2 text-[#10B981]">{formatPct(p.record_exact_match)}</td>
                  <td className="py-2">{formatUsd(p.mean_cost_usd)}</td>
                  <td className="py-2">{p.mean_latency_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card className="p-5">
        <h2 className="font-display text-base font-semibold">
          Strict Pre-Inference Features (No Output Leakage)
        </h2>
        <div className="mt-3 flex flex-wrap gap-2">
          {PRE_INFERENCE_FEATURES.map((f) => (
            <Badge key={f} variant="violet">
              {f}
            </Badge>
          ))}
        </div>
      </Card>
    </div>
  );
}
