import React, { useState } from "react";
import { Lock } from "lucide-react";
import EChartBox from "../../components/EChartBox";
import {
  Badge,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { useDatasetOverviewQuery, useDatasetSamplesQuery } from "../../lib/api";

export default function DatasetExplorerPage() {
  const [split, setSplit] = useState("val");
  const { data: overview, isLoading } = useDatasetOverviewQuery();
  const { data: samplesData, isLoading: samplesLoading } = useDatasetSamplesQuery(split, 6);

  if (isLoading) {
    return <StateNotice type="loading" title="Loading Dataset Manifest..." />;
  }
  if (!overview?.available) {
    return (
      <StateNotice
        type="empty"
        title="Dataset Manifest Missing"
        message="Run scripts/generate_data.py to generate train/val/test splits and manifest.json."
      />
    );
  }

  const diffDist = overview.difficulty_distribution || {};
  const difficulties = ["easy", "medium", "hard", "challenge"];
  const chartOption = {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: { textStyle: { color: "#94A3B8" } },
    grid: { left: 40, right: 20, top: 36, bottom: 28 },
    xAxis: {
      type: "category",
      data: difficulties,
      axisLabel: { color: "#94A3B8" }
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#94A3B8" },
      splitLine: { lineStyle: { color: "#1E293B" } }
    },
    series: ["train", "val", "test"].map((sName, idx) => ({
      name: sName,
      type: "bar",
      data: difficulties.map((d) => diffDist[sName]?.[d] || 0),
      itemStyle: { color: ["#8B5CF6", "#22D3EE", "#10B981"][idx] }
    }))
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 4 · Provenance & Splits"
        title="Dataset Explorer"
        description="Deterministic synthetic & challenge invoice dataset manifest, group-split counts, and safe sample inspection."
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Dataset SHA-256</p>
          <p className="mt-1 truncate font-mono text-xs text-[#22D3EE]" title={overview.dataset_hash}>
            {overview.dataset_hash}
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Train / Val / Test</p>
          <p className="mt-1 font-mono text-lg font-semibold">
            {overview.split_counts.train} / {overview.split_counts.val} / {overview.split_counts.test}
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Duplicates Excluded</p>
          <p className="mt-1 font-mono text-lg font-semibold text-[#10B981]">
            {overview.excluded_count}
          </p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-[#94A3B8]">Seed / Schema</p>
          <p className="mt-1 font-mono text-sm">
            seed={overview.seed} · v{overview.schema_version}
          </p>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="font-display text-base font-semibold">
          Difficulty Distribution by Split
        </h2>
        <div className="mt-3">
          <EChartBox option={chartOption} height={260} />
        </div>
      </Card>

      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
          <div>
            <h2 className="font-display text-base font-semibold">Sample Records</h2>
            <p className="text-xs text-[#94A3B8]">
              Held-out <code className="text-[#F1F5F9]">test</code> split labels are protected and blocked from browsing.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {["train", "val"].map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setSplit(s)}
                className={`rounded-md border px-3 py-1 font-mono text-xs ${
                  split === s
                    ? "border-[#8B5CF6] bg-[#8B5CF6]/20 text-[#F1F5F9]"
                    : "border-slate-800 bg-[#080B12] text-[#94A3B8]"
                }`}
              >
                {s}
              </button>
            ))}
            <Badge variant="amber">
              <Lock className="h-3 w-3" />
              test protected
            </Badge>
          </div>
        </div>

        <div className="mt-4 space-y-3">
          {samplesLoading ? (
            <StateNotice type="loading" title="Loading samples..." />
          ) : (
            (samplesData?.samples || []).map((rec) => (
              <div
                key={rec.example_id}
                className="rounded-lg border border-slate-800 bg-[#080B12] p-3 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono font-semibold text-[#22D3EE]">
                    {rec.example_id}
                  </span>
                  <div className="flex gap-1.5">
                    <Badge>{rec.difficulty}</Badge>
                    <Badge variant="violet">{rec.template_group}</Badge>
                  </div>
                </div>
                <pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] text-[#94A3B8]">
                  {rec.raw_text}
                </pre>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
