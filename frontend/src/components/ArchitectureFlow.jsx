import React from "react";
import { Background, Controls, MarkerType, ReactFlow } from "@xyflow/react";
import "@xyflow/react/dist/style.css";

const BASE_NODE_STYLE = {
  background: "#111827",
  color: "#F1F5F9",
  border: "1px solid rgba(148, 163, 184, 0.25)",
  borderRadius: "10px",
  padding: "10px 14px",
  fontSize: "12px",
  fontFamily: "Inter, sans-serif",
  width: 175
};

const NODES = [
  {
    id: "input",
    position: { x: 20, y: 120 },
    data: { label: "1. Untrusted Input\nInvoice + Policy" },
    style: { ...BASE_NODE_STYLE, borderColor: "rgba(34, 211, 238, 0.5)" }
  },
  {
    id: "featurizer",
    position: { x: 230, y: 120 },
    data: { label: "2. Pre-Inference\n10 Leakage-Free Features" },
    style: BASE_NODE_STYLE
  },
  {
    id: "router",
    position: { x: 440, y: 120 },
    data: { label: "3. Calibrated XGBoost\nIsotonic P(acceptable)" },
    style: {
      ...BASE_NODE_STYLE,
      borderColor: "#8B5CF6",
      boxShadow: "0 0 0 1px rgba(139, 92, 246, 0.35)"
    }
  },
  {
    id: "small",
    position: { x: 660, y: 20 },
    data: { label: "Base / Small Tier\nLowest Cost & Latency" },
    style: BASE_NODE_STYLE
  },
  {
    id: "finetuned",
    position: { x: 660, y: 120 },
    data: { label: "Specialized Tier\nRule Parser / QLoRA SFT" },
    style: { ...BASE_NODE_STYLE, borderColor: "rgba(16, 185, 129, 0.55)" }
  },
  {
    id: "teacher",
    position: { x: 660, y: 220 },
    data: { label: "Teacher / Fallback Tier\nHigh Capability Ceiling" },
    style: BASE_NODE_STYLE
  },
  {
    id: "validator",
    position: { x: 880, y: 120 },
    data: { label: "4. Schema & Math Gate\nBounded 1x Fallback" },
    style: { ...BASE_NODE_STYLE, borderColor: "rgba(16, 185, 129, 0.5)" }
  }
];

const EDGES = [
  {
    id: "e-in-feat",
    source: "input",
    target: "featurizer",
    animated: true,
    style: { stroke: "#22D3EE" },
    markerEnd: { type: MarkerType.ArrowClosed, color: "#22D3EE" }
  },
  {
    id: "e-feat-rtr",
    source: "featurizer",
    target: "router",
    animated: true,
    style: { stroke: "#8B5CF6" },
    markerEnd: { type: MarkerType.ArrowClosed, color: "#8B5CF6" }
  },
  {
    id: "e-rtr-small",
    source: "router",
    target: "small",
    style: { stroke: "#64748B" },
    markerEnd: { type: MarkerType.ArrowClosed, color: "#64748B" }
  },
  {
    id: "e-rtr-ft",
    source: "router",
    target: "finetuned",
    animated: true,
    style: { stroke: "#10B981" },
    markerEnd: { type: MarkerType.ArrowClosed, color: "#10B981" }
  },
  {
    id: "e-rtr-tchr",
    source: "router",
    target: "teacher",
    style: { stroke: "#64748B" },
    markerEnd: { type: MarkerType.ArrowClosed, color: "#64748B" }
  },
  {
    id: "e-small-val",
    source: "small",
    target: "validator",
    style: { stroke: "#475569" }
  },
  {
    id: "e-ft-val",
    source: "finetuned",
    target: "validator",
    animated: true,
    style: { stroke: "#10B981" },
    markerEnd: { type: MarkerType.ArrowClosed, color: "#10B981" }
  },
  {
    id: "e-tchr-val",
    source: "teacher",
    target: "validator",
    style: { stroke: "#475569" }
  }
];

export default function ArchitectureFlow({ height = 310 }) {
  return (
    <div
      style={{ height }}
      className="w-full overflow-hidden rounded-xl border border-slate-800/80 bg-[#080B12]"
    >
      <ReactFlow
        nodes={NODES}
        edges={EDGES}
        fitView
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={false}
        zoomOnScroll={false}
        panOnDrag={false}
      >
        <Background color="#1E293B" gap={24} size={1} />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
