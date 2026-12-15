import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import StudioShell from "./layouts/StudioShell";
import LandingPage from "./pages/LandingPage";
import OverviewPage from "./pages/studio/OverviewPage";
import InferencePlaygroundPage from "./pages/studio/InferencePlaygroundPage";
import ModelArenaPage from "./pages/studio/ModelArenaPage";
import ModelRegistryPage from "./pages/studio/ModelRegistryPage";
import TrainingStudioPage from "./pages/studio/TrainingStudioPage";
import RoutingIntelligencePage from "./pages/studio/RoutingIntelligencePage";
import EvaluationLabPage from "./pages/studio/EvaluationLabPage";
import DatasetExplorerPage from "./pages/studio/DatasetExplorerPage";
import ObservabilityPage from "./pages/studio/ObservabilityPage";
import SafetyPage from "./pages/studio/SafetyPage";
import DocumentationPage from "./pages/studio/DocumentationPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/studio" element={<StudioShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="playground" element={<InferencePlaygroundPage />} />
          <Route path="arena" element={<ModelArenaPage />} />
          <Route path="registry" element={<ModelRegistryPage />} />
          <Route path="training" element={<TrainingStudioPage />} />
          <Route path="routing" element={<RoutingIntelligencePage />} />
          <Route path="evaluation" element={<EvaluationLabPage />} />
          <Route path="datasets" element={<DatasetExplorerPage />} />
          <Route path="observability" element={<ObservabilityPage />} />
          <Route path="safety" element={<SafetyPage />} />
          <Route path="docs" element={<DocumentationPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
