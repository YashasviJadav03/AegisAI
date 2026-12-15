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
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch("/healthz")
      .then((res) => res.json())
      .then((data) => setHealth(data))
      .catch(() => setHealth({ status: "unreachable", mock_mode: true }));
  }, []);

  async function runExtraction(e) {
    e.preventDefault();
    setError(null);
    try {
      const res = await fetch("/v1/extract", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: invoiceText })
      });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      setResult(data);
    } catch (err) {
      setError(err.message);
    }
  }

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
        {activePage === "Extraction Playground" ? (
          <section className="card">
            <h2>Extraction Playground</h2>
            <form onSubmit={runExtraction}>
              <textarea
                rows={5}
                value={invoiceText}
                onChange={(e) => setInvoiceText(e.target.value)}
                placeholder="Paste fictional invoice text..."
              />
              <button type="submit" className="btn-primary">
                Extract Structured Fields
              </button>
            </form>
            {error && <p className="error">Error: {error}</p>}
            {result && (
              <pre className="json-view">{JSON.stringify(result, null, 2)}</pre>
            )}
          </section>
        ) : (
          <section className="card">
            <h2>{activePage}</h2>
            <p className="muted">
              Not measured yet — reports and telemetry will appear here once their corresponding phase artifacts exist.
            </p>
          </section>
        )}
      </main>
    </div>
  );
}
