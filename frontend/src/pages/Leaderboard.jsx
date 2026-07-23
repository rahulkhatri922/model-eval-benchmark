import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { getLeaderboard, getAgreement } from "../api/client";
import { DIMENSIONS, modelColor, fmt } from "../theme";

const CATEGORIES = ["coding", "writing", "reasoning", "factual"];
const DIFFICULTIES = ["easy", "medium", "hard"];

export default function Leaderboard() {
  const [data, setData] = useState(null);
  const [agreement, setAgreement] = useState(null);
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");

  useEffect(() => {
    const params = {};
    if (category) params.category = category;
    if (difficulty) params.difficulty = difficulty;
    getLeaderboard(params).then(setData);
  }, [category, difficulty]);

  useEffect(() => { getAgreement().then(setAgreement); }, []);

  const models = data?.models || [];

  // reshape to [{ dimension, 'gpt-4': 4.2, 'gpt-3.5': 3.1, ... }]
  const chartData = DIMENSIONS.map((dim) => {
    const row = { dimension: dim };
    models.forEach((m) => { row[m.model_name] = m.dimensions[dim] ?? 0; });
    return row;
  });

  return (
    <div>
      <h1 className="page-title">Leaderboard</h1>
      <p className="page-sub">Average human ratings per model, by dimension. Filter to a category or difficulty to slice the benchmark.</p>

      <div className="row" style={{ marginBottom: 20 }}>
        <label className="field">
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label className="field">
          Difficulty
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="">All</option>
            {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
      </div>

      {models.length === 0 ? (
        <div className="empty">No rated responses yet for this filter. Run tasks and rate the responses to populate the leaderboard.</div>
      ) : (
        <>
          <div className="card" style={{ marginBottom: 22 }}>
            <h3 style={{ margin: "0 0 14px" }}>Scores by dimension</h3>
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={chartData} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a3140" vertical={false} />
                <XAxis dataKey="dimension" stroke="#8b94a3" fontSize={12} />
                <YAxis domain={[0, 5]} stroke="#8b94a3" fontSize={12} />
                <Tooltip
                  contentStyle={{ background: "#161b22", border: "1px solid #2a3140", borderRadius: 8 }}
                  cursor={{ fill: "rgba(255,255,255,0.03)" }}
                />
                <Legend />
                {models.map((m, i) => (
                  <Bar
                    key={m.model_name}
                    dataKey={m.model_name}
                    fill={modelColor(m.model_name, i)}
                    radius={[3, 3, 0, 0]}
                    isAnimationActive={false}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="card" style={{ marginBottom: 22, overflowX: "auto" }}>
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Model</th>
                  <th className="num">Overall</th>
                  {DIMENSIONS.map((d) => <th key={d} className="num">{d.slice(0, 4)}</th>)}
                  <th className="num">Ratings</th>
                  <th className="num">Avg latency</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m, i) => (
                  <tr key={m.model_name}>
                    <td>{m.rank}</td>
                    <td>
                      <span className="model-tag">
                        <span className="swatch" style={{ background: modelColor(m.model_name, i) }} />
                        {m.model_name}
                      </span>
                    </td>
                    <td className="num"><strong>{fmt(m.overall, 2)}</strong></td>
                    {DIMENSIONS.map((d) => <td key={d} className="num">{fmt(m.dimensions[d], 2)}</td>)}
                    <td className="num">{m.num_ratings}</td>
                    <td className="num">{m.avg_latency_ms ?? "—"} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      <AgreementPanel agreement={agreement} />
    </div>
  );
}

function AgreementPanel({ agreement }) {
  if (!agreement) return null;
  return (
    <div className="card">
      <h3 style={{ margin: "0 0 6px" }}>Inter-rater agreement</h3>
      <p className="muted" style={{ marginTop: 0, fontSize: 13.5 }}>
        Cohen's kappa and exact agreement across reviewers — how consistently humans score the same
        responses. {agreement.raters?.length > 0 && <>Reviewers: {agreement.raters.join(", ")}.</>}
      </p>
      {!agreement.has_overlap ? (
        <div className="empty">{agreement.interpretation}</div>
      ) : (
        <>
          <div className="stat-tiles" style={{ marginBottom: 16 }}>
            <div className="tile">
              <div className="k">Cohen's κ</div>
              <div className="v tabnums">{fmt(agreement.overall_mean_kappa, 2)}</div>
            </div>
            <div className="tile">
              <div className="k">Exact agreement</div>
              <div className="v tabnums">{fmt(agreement.overall_percent_agreement, 1)}<small>%</small></div>
            </div>
            <div className="tile">
              <div className="k">Interpretation</div>
              <div className="v" style={{ fontSize: 16 }}>{agreement.interpretation}</div>
            </div>
          </div>
          <div style={{ overflowX: "auto" }}>
            <table>
              <thead>
                <tr><th>Dimension</th><th className="num">Mean κ</th><th className="num">Agreement</th></tr>
              </thead>
              <tbody>
                {Object.entries(agreement.per_dimension).map(([dim, v]) => (
                  <tr key={dim}>
                    <td style={{ textTransform: "capitalize" }}>{dim}</td>
                    <td className="num">{fmt(v.mean_kappa, 2)}</td>
                    <td className="num">{v.mean_percent_agreement === null ? "—" : `${fmt(v.mean_percent_agreement, 1)}%`}</td>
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
