import React, { useEffect } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Database,
  ExternalLink,
  FlaskConical,
  GitBranch,
  HelpCircle,
  LayoutDashboard,
  Layers,
  Play,
  Search,
  ShieldCheck,
  Sparkles,
  Swords,
  X
} from "lucide-react";
import { useHealthQuery } from "../lib/api";
import { cn } from "../lib/utils";
import { useStudioStore } from "../store/useStudioStore";
import { Badge } from "../components/ui/Primitives";

export const STUDIO_NAV = [
  { to: "/studio", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/studio/playground", label: "Inference Playground", icon: Play },
  { to: "/studio/arena", label: "Model Arena", icon: Swords },
  { to: "/studio/registry", label: "Model Registry", icon: Layers },
  { to: "/studio/training", label: "Training Studio", icon: Sparkles },
  { to: "/studio/routing", label: "Routing Intelligence", icon: GitBranch },
  { to: "/studio/evaluation", label: "Evaluation Lab", icon: FlaskConical },
  { to: "/studio/datasets", label: "Dataset Explorer", icon: Database },
  { to: "/studio/observability", label: "Observability", icon: Activity },
  { to: "/studio/safety", label: "Validation & Safety", icon: ShieldCheck },
  { to: "/studio/docs", label: "Documentation", icon: BookOpen }
];

export default function StudioShell() {
  const navigate = useNavigate();
  const { data: health, isError: healthErr } = useHealthQuery();
  const {
    sidebarCollapsed,
    toggleSidebar,
    searchOpen,
    setSearchOpen,
    helpOpen,
    setHelpOpen
  } = useStudioStore();
  const [query, setQuery] = React.useState("");

  useEffect(() => {
    function onKeyDown(e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearchOpen(!searchOpen);
      }
      if (e.key === "Escape") {
        setSearchOpen(false);
        setHelpOpen(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [searchOpen, setSearchOpen, setHelpOpen]);

  const filteredNav = STUDIO_NAV.filter((item) =>
    item.label.toLowerCase().includes(query.trim().toLowerCase())
  );

  return (
    <div className="flex min-h-screen bg-[#080B12] text-[#F1F5F9]">
      {/* Collapsible Sidebar */}
      <aside
        aria-label="Engineering Studio Navigation"
        className={cn(
          "sticky top-0 flex h-screen shrink-0 flex-col border-r border-slate-800/80 bg-[#0B101B] transition-all duration-200",
          sidebarCollapsed ? "w-16" : "w-64"
        )}
      >
        <div className="flex h-14 items-center justify-between border-b border-slate-800/80 px-3">
          <NavLink to="/" className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#8B5CF6]/20 border border-[#8B5CF6]/50 font-display text-sm font-bold text-[#C4B5FD]">
              A
            </div>
            {!sidebarCollapsed && (
              <div className="truncate">
                <span className="font-display text-sm font-semibold text-[#F1F5F9]">
                  AegisAI
                </span>
                <span className="ml-1.5 font-mono text-[10px] text-[#22D3EE]">
                  STUDIO
                </span>
              </div>
            )}
          </NavLink>
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="rounded-md p-1 text-[#94A3B8] hover:bg-slate-800 hover:text-[#F1F5F9]"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-2">
          {STUDIO_NAV.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                title={sidebarCollapsed ? item.label : undefined}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-lg px-2.5 py-2 text-xs font-medium transition-colors",
                    isActive
                      ? "bg-[#8B5CF6]/15 text-[#F1F5F9] border border-[#8B5CF6]/40"
                      : "text-[#94A3B8] hover:bg-slate-800/60 hover:text-[#F1F5F9] border border-transparent"
                  )
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/80 p-3">
          {!sidebarCollapsed ? (
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-[11px]">
                <span className="text-[#94A3B8]">API Gateway</span>
                <span
                  className={cn(
                    "font-mono",
                    healthErr ? "text-amber-400" : "text-[#10B981]"
                  )}
                >
                  {healthErr ? "unreachable" : health?.status || "checking"}
                </span>
              </div>
              {health?.mock_mode && (
                <Badge variant="amber" className="w-full justify-center">
                  MOCK MODE ACTIVE
                </Badge>
              )}
            </div>
          ) : (
            <div
              title={healthErr ? "API unreachable" : `API: ${health?.status || "checking"}`}
              className={cn(
                "mx-auto h-2.5 w-2.5 rounded-full",
                healthErr ? "bg-amber-400" : "bg-[#10B981]"
              )}
            />
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-slate-800/80 bg-[#080B12]/90 px-4 backdrop-blur-sm sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="flex items-center gap-2 rounded-lg border border-slate-800 bg-[#111827] px-3 py-1.5 text-xs text-[#94A3B8] hover:border-slate-700 hover:text-[#F1F5F9]"
            >
              <Search className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Jump to studio module...</span>
              <kbd className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                Ctrl+K
              </kbd>
            </button>
          </div>

          <div className="flex items-center gap-2">
            {health?.mock_mode ? (
              <Badge variant="amber">Mock Mode</Badge>
            ) : (
              <Badge variant="emerald">Live Deterministic</Badge>
            )}
            <button
              type="button"
              onClick={() => setHelpOpen(true)}
              aria-label="Contextual help"
              className="rounded-lg border border-slate-800 bg-[#111827] p-1.5 text-[#94A3B8] hover:text-[#F1F5F9]"
            >
              <HelpCircle className="h-4 w-4" />
            </button>
            <NavLink
              to="/"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-[#111827] px-3 py-1.5 text-xs font-medium text-[#94A3B8] hover:text-[#F1F5F9]"
            >
              <span>Public Site</span>
              <ExternalLink className="h-3 w-3" />
            </NavLink>
          </div>
        </header>

        <main className="flex-1 bg-grid-subtle p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>

      {/* Global Search / Command Palette */}
      {searchOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 pt-24 px-4"
          onClick={() => setSearchOpen(false)}
        >
          <div
            className="w-full max-w-lg rounded-xl border border-slate-700 bg-[#111827] p-3 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-slate-800 pb-2">
              <Search className="h-4 w-4 text-[#94A3B8]" />
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search studio modules..."
                className="w-full bg-transparent text-sm text-[#F1F5F9] placeholder-[#64748B] focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setSearchOpen(false)}
                className="rounded p-1 text-[#94A3B8] hover:text-[#F1F5F9]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-2 max-h-72 space-y-1 overflow-y-auto">
              {filteredNav.map((item) => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.to}
                    type="button"
                    onClick={() => {
                      navigate(item.to);
                      setSearchOpen(false);
                      setQuery("");
                    }}
                    className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm text-[#F1F5F9] hover:bg-[#8B5CF6]/15"
                  >
                    <Icon className="h-4 w-4 text-[#22D3EE]" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Contextual Help Drawer */}
      {helpOpen && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-black/60"
          onClick={() => setHelpOpen(false)}
        >
          <div
            className="h-full w-full max-w-md border-l border-slate-800 bg-[#111827] p-6 overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h2 className="font-display text-lg font-semibold">Platform Guide</h2>
              <button
                type="button"
                onClick={() => setHelpOpen(false)}
                className="rounded p-1 text-[#94A3B8] hover:text-[#F1F5F9]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 space-y-4 text-xs leading-relaxed text-[#94A3B8]">
              <p>
                <strong className="text-[#F1F5F9]">AegisAI</strong> is an adaptive LLM
                training, routing, evaluation, and inference optimization platform.
              </p>
              <div>
                <p className="font-mono text-[11px] uppercase text-[#22D3EE]">
                  Routing & Fallback
                </p>
                <p className="mt-1">
                  Before inference, 10 leakage-free features are extracted. The
                  calibrated XGBoost router estimates acceptability probabilities and
                  picks the cheapest candidate meeting your quality, latency, and cost
                  budget, with at most 1 bounded fallback on schema/arithmetic failure.
                </p>
              </div>
              <div>
                <p className="font-mono text-[11px] uppercase text-[#22D3EE]">
                  Data Integrity
                </p>
                <p className="mt-1">
                  All displayed metrics originate from live API telemetry or stored
                  evaluation reports in <code className="text-[#F1F5F9]">reports/</code>.
                  Mock adapters are explicitly labeled.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
