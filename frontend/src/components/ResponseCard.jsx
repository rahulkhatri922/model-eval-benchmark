import { useState } from "react";
import { ModelTag, DIMENSIONS, fmt } from "../theme";
import RatingSliders from "./RatingSliders";

export default function ResponseCard({ response, index, onRated }) {
  const [open, setOpen] = useState(false);
  const summary = response.summary || { dimensions: {}, overall: null, num_ratings: 0 };

  return (
    <div className="card">
      <div className="resp-head">
        <ModelTag name={response.model_name} index={index} />
        <span className="score-badge">
          {fmt(summary.overall, 2)}
          <small>/5</small>
        </span>
      </div>

      {response.is_error && (
        <p className="chip hard" style={{ marginBottom: 8 }}>fell back to mock</p>
      )}

      <div className="resp-body">{response.response_text}</div>

      <div className="meta-line">
        <span>{response.latency_ms} ms</span>
        <span>{response.token_count} tok</span>
        <span>{summary.num_ratings} rating{summary.num_ratings === 1 ? "" : "s"}</span>
      </div>

      {summary.num_ratings > 0 && (
        <div className="row" style={{ marginTop: 10, gap: 14 }}>
          {DIMENSIONS.map((d) => (
            <span key={d} className="mono" style={{ fontSize: 12, color: "var(--muted)" }}>
              {d.slice(0, 3)} <strong style={{ color: "var(--ink)" }}>{fmt(summary.dimensions[d], 1)}</strong>
            </span>
          ))}
        </div>
      )}

      <div className="divider" style={{ margin: "14px 0" }} />
      <button onClick={() => setOpen((o) => !o)} style={{ width: "100%" }}>
        {open ? "Hide rating" : summary.num_ratings > 0 ? "Rate again / edit" : "Rate this response"}
      </button>
      {open && (
        <div style={{ marginTop: 14 }}>
          <RatingSliders response={response} onSaved={() => { setOpen(false); onRated?.(); }} />
        </div>
      )}
    </div>
  );
}
