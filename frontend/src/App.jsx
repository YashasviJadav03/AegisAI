import React, { useEffect, useState } from "react";

const PAGES = [
  "Extraction Playground",
  "Model Comparison",
  "Routing Inspector",
  "Experiments",
  "Dataset Overview",
  "Inference Monitor",
  "Safety & Evaluation"
];

export default function App() {
  const [activePage, setActivePage] = useState(PAGES[0]);
  const [health, setHealth] = useState({ status: "checking", mock_mode: true });
  const [invoiceText, setInvoiceText] = useState(
    "Invoice INV-101, dated 2026-01-15, Vendor Demo Supplies, USD, 2 pens at 1.50 each, subtotal 3.00, tax 0.30, total 3.30"
  );
  const [qualityThreshold, setQualityThreshold] = useState(0.85);
  const [maxLatencyMs, setMaxLatencyMs] = useState(5000);
  const [maxCostUsd, setMaxCostUsd] = useState(0.05);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const [experiments, setExperiments] = useState(null);
  const [modelsInfo, setModelsInfo] = useState(null);
  const [metricsSummary, setMetricsSummary] = useState(null);
  const [datasetOverview, setDatasetOverview] = useState(null);
  const [traceId, setTraceId] = useState("");
  const [traceResult, setTraceResult] = useState(null);

  useEffect(() => {
    fetch("/healthz")
      .then((res) => res.json())
      .then((data) => setHealth(data))
      .catch(() => setHealth({ status: "unreachable", mock_mode: true }));

    fetch("/v1/experiments")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setExperiments(data?.reports || {}))
      .catch(() => setExperiments({}));

    fetch("/v1/models")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setModelsInfo(data))
      .catch(() => setModelsInfo(null));

    fetch("/v1/dataset/overview")
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setDatasetOverview(data))
      .catch(() => setDatasetOverview(null));
  }, []);

  useEffect(() => {
    if (activePage === "Inference Monitor") {
      fetch("/v1/metrics/summary")
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => setMetricsSummary(data))
        .catch(() => setMetricsSummary(null));
    }
  }, [activePage]);

  async function runExtraction(e) {
    e.preventDefault();
    setError(null);
    try {
      const res = await fetch("/v1/extract", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: invoiceText,
          policy: {
            quality_threshold: Number(qualityThreshold),
            max_latency_ms: Number(maxLatencyMs),
            max_cost_usd: Number(maxCostUsd)
          }
        })
      });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      setResult(data);
      setTraceId(data.request_id);
      setTraceResult(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function lookupTrace(e) {
    e.preventDefault();
    if (!traceId.trim()) return;
    const res = await fetch(`/v1/requests/${encodeURIComponent(traceId.trim())}`);
    if (res.ok) {
      setTraceResult(await res.json());
    } else {
      setTraceResult({ error: `HTTP ${res.status}` });
    }
  }

  const evalReport = experiments?.eval_val || experiments?.baseline_val;
  const routerReport = experiments?.router_eval_val;
  const promoReport = experiments?.registry_promotion;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>AegisAI</h1>
          <p className="subtitle">Adaptive LLM Training, Routing & Inference Platform</p>
        </div>
        <div className="badges">
          {health.mock_mode && <span className="badge badge-warn">MOCK MODE</span>}
          <span className="badge badge-ok">API: {health.status}</span>
        </div>
      </header>

      <nav className="nav-tabs">
        {PAGES.map((page) => (
          <button
            key={page}
            className={page === activePage ? "tab active" : "tab"}
            onClick={() => setActivePage(page)}
          >
            {page}
          </button>
        ))}
      </nav>

      <main className="content">
        {activePage === "Extraction Playground" && (
          <section className="card">
            <h2>Extraction Playground</h2>
            <form onSubmit={runExtraction}>
              <textarea
                rows={5}
                value={invoiceText}
                onChange={(e) => setInvoiceText(e.target.value)}
                placeholder="Paste fictional invoice text..."
              />
              <div className="policy-grid">
                <label>
                  Quality Threshold
                  <input
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={qualityThreshold}
                    onChange={(e) => setQualityThreshold(e.target.value)}
                  />
                </label>
                <label>
                  Max Latency (ms)
                  <input
                    type="number"
                    min="50"
                    max="120000"
                    value={maxLatencyMs}
                    onChange={(e) => setMaxLatencyMs(e.target.value)}
                  />
                </label>
                <label>
                  Max Cost (USD)
                  <input
                    type="number"
                    step="0.001"
                    min="0"
                    value={maxCostUsd}
                    onChange={(e) => setMaxCostUsd(e.target.value)}
                  />
                </label>
              </div>
              <button type="submit" className="btn-primary">
                Extract Structured Fields
              </button>
            </form>
            {error && <p className="error">Error: {error}</p>}
            {result && <pre className="json-view">{JSON.stringify(result, null, 2)}</pre>}
          </section>
        )}

        {activePage === "Model Comparison" && (
          <section className="card">
            <h2>Model Comparison ({evalReport?.split || "val"} split)</h2>
            {!evalReport?.models ? (
              <p className="muted">Not measured yet — run scripts/evaluate.py first.</p>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Mock?</th>
                    <th>Schema Validity</th>
                    <th>Record EM</th>
                    <th>Line Item F1</th>
                    <th>p95 Latency (ms)</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(evalReport.models).map(([key, entry]) => (
                    <tr key={key}>
                      <td>{key}</td>
                      <td>{String(entry.is_mock)}</td>
                      <td>{entry.metrics.overall.schema_validity}</td>
                      <td>{entry.metrics.overall.record_exact_match}</td>
                      <td>{entry.metrics.overall.line_item_f1}</td>
                      <td>{entry.metrics.overall.latency_ms.p95}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        )}

        {activePage === "Routing Inspector" && (
          <section className="card">
            <h2>Routing Inspector</h2>
            <form onSubmit={lookupTrace} className="inline-form">
              <input
                type="text"
                value={traceId}
                onChange={(e) => setTraceId(e.target.value)}
                placeholder="Enter request_id (e.g. req_...)"
              />
              <button type="submit" className="btn-primary">Inspect Trace</button>
            </form>
            {traceResult ? (
              <pre className="json-view">{JSON.stringify(traceResult, null, 2)}</pre>
            ) : (
              <p className="muted">Run an extraction or enter a request_id to inspect routing attempts.</p>
            )}
            {routerReport?.policy_comparison_val && (
              <>
                <h3>Validation Policy Comparison</h3>
                <pre className="json-view">
                  {JSON.stringify(routerReport.policy_comparison_val, null, 2)}
                </pre>
              </>
            )}
          </section>
        )}

        {activePage === "Experiments" && (
          <section className="card">
            <h2>Experiments & Training Status</h2>
            {!experiments || Object.keys(experiments).length === 0 ? (
              <p className="muted">Not measured yet — no stored experiment reports found.</p>
            ) : (
              <pre className="json-view">
                {JSON.stringify(
                  {
                    train_status: experiments.train_status || "not measured",
                    teacher_audit_train: experiments.teacher_audit_train || "not measured",
                    models_registered: modelsInfo?.models || []
                  },
                  null,
                  2
                )}
              </pre>
            )}
          </section>
        )}

        {activePage === "Dataset Overview" && (
          <section className="card">
            <h2>Dataset Overview</h2>
            {!datasetOverview?.available ? (
              <p className="muted">Not measured yet — run scripts/generate_data.py first.</p>
            ) : (
              <pre className="json-view">{JSON.stringify(datasetOverview, null, 2)}</pre>
            )}
          </section>
        )}

        {activePage === "Inference Monitor" && (
          <section className="card">
            <h2>Inference Monitor</h2>
            {!metricsSummary ? (
              <p className="muted">Not measured yet — no inference telemetry recorded.</p>
            ) : (
              <pre className="json-view">{JSON.stringify(metricsSummary, null, 2)}</pre>
            )}
          </section>
        )}

        {activePage === "Safety & Evaluation" && (
          <section className="card">
            <h2>Safety, Forgetting Audit & Registry Gate</h2>
            {!evalReport?.forgetting_audit && !promoReport ? (
              <p className="muted">Not measured yet — run Phase 3 evaluation and forgetting audit.</p>
            ) : (
              <pre className="json-view">
                {JSON.stringify(
                  {
                    forgetting_audit: evalReport?.forgetting_audit || "not measured",
                    registry_promotion: promoReport || "not measured"
                  },
                  null,
                  2
                )}
              </pre>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
