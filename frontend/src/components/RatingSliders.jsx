import { useState } from "react";
import { DIMENSIONS } from "../theme";
import { rateResponse } from "../api/client";

const START = { accuracy: 3, coherence: 3, completeness: 3, helpfulness: 3 };

export default function RatingSliders({ response, onSaved, defaultRater = "reviewer" }) {
  const existing = response.ratings?.find((r) => r.rated_by === defaultRater);
  const [scores, setScores] = useState(existing ? { ...START, ...existing.scores } : START);
  const [rater, setRater] = useState(defaultRater);
  const [notes, setNotes] = useState(existing?.notes || "");
  const [saving, setSaving] = useState(false);

  const set = (dim, val) => setScores((s) => ({ ...s, [dim]: Number(val) }));

  async function save() {
    setSaving(true);
    try {
      await rateResponse(response.id, { rated_by: rater || "reviewer", notes, ...scores });
      onSaved?.();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="grid" style={{ gap: 6 }}>
      {DIMENSIONS.map((dim) => (
        <div className="slider-row" key={dim}>
          <label htmlFor={`${response.id}-${dim}`}>{dim}</label>
          <input
            id={`${response.id}-${dim}`}
            type="range"
            min="1"
            max="5"
            step="1"
            value={scores[dim]}
            onChange={(e) => set(dim, e.target.value)}
          />
          <span className="val">{scores[dim]}</span>
        </div>
      ))}
      <div className="row" style={{ marginTop: 8 }}>
        <input
          type="text"
          aria-label="Reviewer name"
          value={rater}
          onChange={(e) => setRater(e.target.value)}
          placeholder="reviewer"
          style={{ width: 130 }}
        />
        <input
          type="text"
          aria-label="Notes"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Notes (optional)"
          style={{ flex: 1, minWidth: 120 }}
        />
        <button className="btn-primary" onClick={save} disabled={saving}>
          {saving ? "Saving…" : existing ? "Update rating" : "Save rating"}
        </button>
      </div>
    </div>
  );
}
