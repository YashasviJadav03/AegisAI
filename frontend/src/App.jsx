import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import StudioShell from "./layouts/StudioShell";
import LandingPage from "./pages/LandingPage";
import OverviewPage from "./pages/studio/OverviewPage";
import ComingInPhasePage from "./pages/studio/ComingInPhasePage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/studio" element={<StudioShell />}>
          <Route index element={<OverviewPage />} />
          <Route
            path="playground"
            element={
              <ComingInPhasePage
                title="Inference Playground"
                phase="Phase 2"
                description="Three-stage interactive extraction, live routing visualization, and structured output inspector."
              />
            }
          />
          <Route
            path="arena"
            element={
              <ComingInPhasePage
                title="Model Arena"
                phase="Phase 3"
                description="Side-by-side comparison across available models with field-level diff highlighting."
              />
            }
          />
          <Route
            path="registry"
            element={
              <ComingInPhasePage
                title="Model Registry"
                phase="Phase 3"
                description="Model profiles, revisions, LoRA configuration, model cards, and promotion gates."
              />
            }
          />
          <Route
            path="training"
            element={
              <ComingInPhasePage
                title="Training Studio"
                phase="Phase 4"
                description="MLflow experiments, QLoRA hyperparameters, loss curves, and checkpoint lineage."
              />
            }
          />
          <Route
            path="routing"
            element={
              <ComingInPhasePage
                title="Routing Intelligence"
                phase="Phase 5"
                description="Pre-inference features, calibrated XGBoost probabilities, and static baseline comparisons."
              />
            }
          />
          <Route
            path="evaluation"
            element={
              <ComingInPhasePage
                title="Evaluation Laboratory"
                phase="Phase 5"
                description="Field-level accuracy, forgetting audits, calibration plots, and Pareto frontier."
              />
            }
          />
          <Route
            path="datasets"
            element={
              <ComingInPhasePage
                title="Dataset Explorer"
                phase="Phase 4"
                description="Dataset versions, split statistics, difficulty distribution, and data card."
              />
            }
          />
          <Route
            path="observability"
            element={
              <ComingInPhasePage
                title="Inference Observability"
                phase="Phase 6"
                description="Request-level traces, latency breakdowns, token usage, and error monitoring."
              />
            }
          />
          <Route
            path="safety"
            element={
              <ComingInPhasePage
                title="Validation & Safety"
                phase="Phase 6"
                description="Schema/arithmetic checks, prompt-injection challenges, and bounded fallback events."
              />
            }
          />
          <Route
            path="docs"
            element={
              <ComingInPhasePage
                title="Documentation"
                phase="Phase 6"
                description="Quick-start guide, architecture reference, glossary, and API documentation."
              />
            }
          />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
