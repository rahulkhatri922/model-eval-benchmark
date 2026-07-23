// Shared display helpers: model colors, dimension list, formatting.

export const DIMENSIONS = ["accuracy", "coherence", "completeness", "helpfulness"];

export const MODEL_COLORS = {
  "gpt-4": "#10a37f",
  "gpt-3.5": "#6ea8fe",
  claude: "#d9944e",
};

const PALETTE = ["#e0b857", "#79c0ff", "#7ee787", "#d2a8ff", "#ffa657", "#f85149"];

export function modelColor(name, index = 0) {
  return MODEL_COLORS[name] || PALETTE[index % PALETTE.length];
}

export function ModelTag({ name, index }) {
  return (
    <span className="model-tag">
      <span className="swatch" style={{ background: modelColor(name, index) }} />
      {name}
    </span>
  );
}

export function fmt(value, digits = 2) {
  if (value === null || value === undefined) return "—";
  return Number(value).toFixed(digits);
}
