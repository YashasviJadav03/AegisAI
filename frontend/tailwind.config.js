/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#080B12",
        graphite: "#111827",
        "graphite-elevated": "#161F30",
        violet: {
          accent: "#8B5CF6",
          soft: "rgba(139, 92, 246, 0.14)"
        },
        cyan: {
          accent: "#22D3EE",
          soft: "rgba(34, 211, 238, 0.12)"
        },
        emerald: {
          accent: "#10B981",
          soft: "rgba(16, 185, 129, 0.12)"
        },
        ink: {
          primary: "#F1F5F9",
          secondary: "#94A3B8",
          muted: "#64748B"
        }
      },
      fontFamily: {
        display: ["'Space Grotesk'", "system-ui", "sans-serif"],
        sans: ["'Inter'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"]
      },
      backgroundImage: {
        "aegis-grid":
          "linear-gradient(to right, rgba(148, 163, 184, 0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(148, 163, 184, 0.06) 1px, transparent 1px)"
      },
      backgroundSize: {
        "aegis-grid": "36px 36px"
      }
    }
  },
  plugins: []
};
