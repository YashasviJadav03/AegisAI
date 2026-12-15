import React from "react";
import { AlertTriangle, CheckCircle2, Info, Loader2, WifiOff } from "lucide-react";
import { cn } from "../../lib/utils";

export function Card({ className, children, ...props }) {
  return (
    <div
      className={cn(
        "rounded-xl border border-slate-800/80 bg-[#111827]/90 shadow-sm",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export function Badge({ variant = "default", className, children }) {
  const styles = {
    default: "border-slate-700/80 bg-slate-800/70 text-[#94A3B8]",
    violet: "border-[#8B5CF6]/40 bg-[#8B5CF6]/15 text-[#C4B5FD]",
    cyan: "border-[#22D3EE]/40 bg-[#22D3EE]/12 text-[#67E8F9]",
    emerald: "border-[#10B981]/40 bg-[#10B981]/12 text-[#6EE7B7]",
    amber: "border-amber-500/40 bg-amber-500/12 text-amber-300",
    rose: "border-rose-500/40 bg-rose-500/12 text-rose-300"
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium",
        styles[variant] || styles.default,
        className
      )}
    >
      {children}
    </span>
  );
}

export function Button({ variant = "primary", size = "md", className, children, ...props }) {
  const variants = {
    primary:
      "bg-[#8B5CF6] text-white hover:bg-[#7C3AED] border border-[#8B5CF6]/60 shadow-sm shadow-[#8B5CF6]/20",
    secondary:
      "bg-[#161F30] text-[#F1F5F9] hover:bg-slate-800 border border-slate-700/80",
    ghost: "bg-transparent text-[#94A3B8] hover:text-[#F1F5F9] hover:bg-slate-800/60"
  };
  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-5 py-2.5 text-sm"
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:opacity-50 disabled:pointer-events-none",
        variants[variant] || variants.primary,
        sizes[size] || sizes.md,
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function SectionHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="flex flex-col gap-3 border-b border-slate-800/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div>
        {eyebrow && (
          <p className="font-mono text-xs uppercase tracking-widest text-[#22D3EE]">
            {eyebrow}
          </p>
        )}
        <h1 className="mt-1 font-display text-2xl font-semibold text-[#F1F5F9]">
          {title}
        </h1>
        {description && (
          <p className="mt-1 max-w-2xl text-sm text-[#94A3B8]">{description}</p>
        )}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}

export function StateNotice({ type = "info", title, message }) {
  const map = {
    loading: {
      icon: Loader2,
      spin: true,
      border: "border-slate-800 bg-[#111827]",
      color: "text-[#22D3EE]"
    },
    empty: {
      icon: Info,
      border: "border-slate-800 bg-[#111827]/70",
      color: "text-[#94A3B8]"
    },
    error: {
      icon: AlertTriangle,
      border: "border-rose-500/30 bg-rose-500/10",
      color: "text-rose-300"
    },
    disconnected: {
      icon: WifiOff,
      border: "border-amber-500/30 bg-amber-500/10",
      color: "text-amber-300"
    },
    success: {
      icon: CheckCircle2,
      border: "border-[#10B981]/30 bg-[#10B981]/10",
      color: "text-[#10B981]"
    }
  };
  const cfg = map[type] || map.empty;
  const Icon = cfg.icon;
  return (
    <div className={cn("flex items-start gap-3 rounded-xl border p-4", cfg.border)}>
      <Icon className={cn("mt-0.5 h-4 w-4 shrink-0", cfg.color, cfg.spin && "animate-spin")} />
      <div>
        {title && <p className="text-sm font-medium text-[#F1F5F9]">{title}</p>}
        {message && <p className="mt-0.5 text-xs text-[#94A3B8]">{message}</p>}
      </div>
    </div>
  );
}
