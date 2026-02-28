/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        "autosense-dark": "#0f1117",
        "autosense-panel": "#1a1d2e",
        "autosense-border": "#2a2d3e",
        "autosense-accent": "#4f8ef7",
        "status-ok": "#22c55e",
        "status-warn": "#f59e0b",
        "status-crit": "#ef4444",
      },
      fontFamily: {
        mono: ["JetBrains Mono", "Fira Code", "Cascadia Code", "monospace"],
      },
    },
  },
  plugins: [],
};
