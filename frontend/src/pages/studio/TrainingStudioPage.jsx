import React from "react";
import { Sparkles } from "lucide-react";
import {
  Badge,
  Card,
  SectionHeader,
  StateNotice
} from "../../components/ui/Primitives";
import { useExperimentsQuery, useTrainingRunsQuery } from "../../lib/api";

export default function TrainingStudioPage() {
  const { data: runsData, isLoading } = useTrainingRunsQuery();
  const { data: expData } = useExperimentsQuery();

  const trainStatus = expData?.reports?.train_status;
  const teacherAudit = expData?.reports?.teacher_audit_train;
  const mlflowRuns = runsData?.mlflow_runs || [];

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="Phase 4 · QLoRA & MLflow"
        title="Training Studio"
        description="Inspect actual MLflow experiment runs, teacher distillation audit stats, and QLoRA training-readiness status."
      />

      {runsData && !runsData.training_controls_enabled && (
        <StateNotice
          type="info"
          title="Read-Only Training Telemetry"
          message={runsData.reason}
        />
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">Latest QLoRA Status</h2>
            {trainStatus && <Badge variant="amber">{trainStatus.status}</Badge>}
          </div>
          {trainStatus ? (
            <div className="mt-4 space-y-2 font-mono text-xs">
              <p className="text-[#94A3B8]">
                MLflow Run ID: <span className="text-[#F1F5F9]">{trainStatus.mlflow_run_id}</span>
              </p>
              {trainStatus.train_loss != null && (
                <p className="text-[#94A3B8]">
                  Train Loss:{" "}
                  <span className="text-[#10B981]">
                    {Number(trainStatus.train_loss).toFixed(4)}
                  </span>
                </p>
              )}
              {trainStatus.output_dir && (
                <p className="text-[#94A3B8]">
                  Output Dir: <span className="text-[#F1F5F9]">{trainStatus.output_dir}</span>
                </p>
              )}
              {trainStatus.train_count != null && (
                <p className="text-[#94A3B8]">
                  Train / Val Count:{" "}
                  <span className="text-[#F1F5F9]">
                    {trainStatus.train_count} / {trainStatus.val_count}
                  </span>
                </p>
              )}
              {trainStatus.reason && (
                <p className="text-[#94A3B8]">
                  Reason: <span className="text-[#F1F5F9]">{trainStatus.reason}</span>
                </p>
              )}
            </div>
          ) : (
            <div className="mt-3">
              <StateNotice type="empty" title="No Training Status Artifact" />
            </div>
          )}
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">
              Teacher Audit (Train Split Only)
            </h2>
            {teacherAudit && (
              <Badge variant="cyan">
                Rate: {(teacherAudit.acceptance_rate * 100).toFixed(1)}%
              </Badge>
            )}
          </div>
          {teacherAudit ? (
            <div className="mt-4 grid grid-cols-2 gap-2 font-mono text-xs">
              <div className="rounded bg-[#080B12] p-2.5">
                Teacher: {teacherAudit.teacher_model_id}
              </div>
              <div className="rounded bg-[#080B12] p-2.5">
                Accepted: {teacherAudit.accepted_count} / {teacherAudit.total_records}
              </div>
              <div className="rounded bg-[#080B12] p-2.5">
                In Tokens: {teacherAudit.total_input_tokens}
              </div>
              <div className="rounded bg-[#080B12] p-2.5">
                Out Tokens: {teacherAudit.total_output_tokens}
              </div>
            </div>
          ) : (
            <div className="mt-3">
              <StateNotice type="empty" title="No Teacher Audit Report" />
            </div>
          )}
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3">
          <h2 className="flex items-center gap-2 font-display text-sm font-semibold">
            <Sparkles className="h-4 w-4 text-[#8B5CF6]" />
            MLflow Experiment Runs
          </h2>
          <Badge>{mlflowRuns.length} runs</Badge>
        </div>
        {isLoading ? (
          <div className="p-5">
            <StateNotice type="loading" title="Loading MLflow runs..." />
          </div>
        ) : mlflowRuns.length === 0 ? (
          <div className="p-5">
            <StateNotice
              type="empty"
              title="No MLflow Runs Found"
              message="Run scripts/train_qlora.py to log parameters and artifacts to MLflow."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-slate-800 bg-[#0B101B] text-[11px] uppercase text-[#94A3B8]">
                <tr>
                  <th className="px-4 py-2.5">Run ID</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Base Model</th>
                  <th className="px-4 py-2.5">LoRA r</th>
                  <th className="px-4 py-2.5">LR</th>
                  <th className="px-4 py-2.5">CUDA</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {mlflowRuns.map((run) => (
                  <tr key={run.run_id}>
                    <td className="px-4 py-2.5 text-[#22D3EE]">{run.run_id.slice(0, 12)}</td>
                    <td className="px-4 py-2.5">{run.status}</td>
                    <td className="px-4 py-2.5">{run.params?.base_model_id || "—"}</td>
                    <td className="px-4 py-2.5">{run.params?.lora_r || "—"}</td>
                    <td className="px-4 py-2.5">{run.params?.learning_rate || "—"}</td>
                    <td className="px-4 py-2.5">{String(run.params?.cuda_available ?? "—")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
