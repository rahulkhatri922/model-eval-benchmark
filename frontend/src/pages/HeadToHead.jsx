import { useEffect, useMemo, useState } from "react";
import { getModels, getHeadToHead } from "../api/client";
import { modelColor, fmt } from "../theme";

export default function HeadToHead() {
  const [models, setModels] = useState([]);
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getModels().then((d) => {
      setModels(d.models);
      if (d.models.length >= 2) { setA(d.models[0]); setB(d.models[1]); }
    });
  }, []);

  useEffect(() => {
    if (!a || !b || a === b) { setResult(null); return; }
    setLoading(true);
    getHeadToHead({ model_a: a, model_b: b })
      .then(setResult)
      .finally(() => setLoading(false));
  }, [a, b]);

  const bar = useMemo(() => {
    if (!result || !result.compared_tasks) return null;
    const total = result.compared_tasks;
    return {
      a: (result.wins_a / total) * 100,
      t: (result.ties / total) * 100,
      b: (result.wins_b / total) * 100,
    };
  }, [result]);

  return (
    <div>
      <h1 className="page-title">Head-to-head</h1>
      <p className="page-sub">Pick two models and compare them task-by-task across every response both were rated on — arena-style win / loss / tie.</p>

      <div className="row" style={{ marginBottom: 22 }}>
        <label className="field">
          Model A
          <select value={a} onChange={(e) => setA(e.target.value)}>
            {models.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </label>
        <span className="muted" style={{ alignSelf: "flex-end", padding: "0 4px 10px" }}>vs</span>
        <label className="field">
          Model B
          <select value={b} onChange={(e) => setB(e.target.value)}>
            {models.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </label>
      </div>

      {a === b ? (
        <div className="empty">Pick two different models.</div>
      ) : loading ? (
        <p className="muted"><span className="spinner" /> Comparing…</p>
      ) : !result || result.compared_tasks === 0 ? (
        <div className="empty">No tasks where both models have been rated yet. Rate some responses first.</div>
      ) : (
        <>
          <div className="stat-tiles" style={{ marginBottom: 18 }}>
            <div className="tile">
              <div className="k" style={{ color: modelColor(a, 0) }}>{a} wins</div>
              <div className="v tabnums">{result.wins_a}<small> / {result.compared_tasks}</small></div>
            </div>
            <div className="tile">
              <div className="k">Ties</div>
              <div className="v tabnums">{result.ties}</div>
            </div>
            <div className="tile">
              <div className="k" style={{ color: modelColor(b, 1) }}>{b} wins</div>
              <div className="v tabnums">{result.wins_b}<small> / {result.compared_tasks}</small></div>
            </div>
          </div>

          {bar && (
            <div style={{ display: "flex", height: 28, borderRadius: 8, overflow: "hidden", marginBottom: 22, border: "1px solid var(--border)" }}>
              <div style={{ width: `${bar.a}%`, background: modelColor(a, 0) }} title={`${a}: ${fmt(result.win_rate_a, 1)}%`} />
              <div style={{ width: `${bar.t}%`, background: "#3a4252" }} title={`ties`} />
              <div style={{ width: `${bar.b}%`, background: modelColor(b, 1) }} title={`${b}: ${fmt(result.win_rate_b, 1)}%`} />
            </div>
          )}

          <div className="card" style={{ overflowX: "auto" }}>
            <table>
              <thead>
                <tr>
                  <th>Task</th>
                  <th className="num" style={{ color: modelColor(a, 0) }}>{a}</th>
                  <th className="num" style={{ color: modelColor(b, 1) }}>{b}</th>
                  <th>Winner</th>
                </tr>
              </thead>
              <tbody>
                {result.per_task.map((row) => (
                  <tr key={row.task_id}>
                    <td>#{row.task_id}</td>
                    <td className="num">{fmt(row.score_a, 2)}</td>
                    <td className="num">{fmt(row.score_b, 2)}</td>
                    <td>{row.winner === "tie" ? <span className="muted">tie</span> : row.winner}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
