import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getTask, runTask } from "../api/client";
import { ModelTag } from "../theme";

export default function RunPage() {
  const { id } = useParams();
  const [task, setTask] = useState(null);
  const [responses, setResponses] = useState([]);
  const [running, setRunning] = useState(false);
  const [mode, setMode] = useState(null);

  useEffect(() => {
    getTask(id).then(setTask);
  }, [id]);

  async function run() {
    setRunning(true);
    setResponses([]);
    try {
      const data = await runTask(id);
      setMode(data.mode);
      // reveal responses one-by-one for a "streaming in" feel
      const incoming = data.responses;
      for (let i = 0; i < incoming.length; i++) {
        // eslint-disable-next-line no-await-in-loop
        await new Promise((r) => setTimeout(r, 220));
        setResponses((prev) => [...prev, incoming[i]]);
      }
    } finally {
      setRunning(false);
    }
  }

  if (!task) return <p className="muted"><span className="spinner" /> Loading…</p>;

  return (
    <div>
      <Link to="/" className="muted" style={{ fontSize: 13 }}>← All tasks</Link>
      <h1 className="page-title" style={{ marginTop: 10 }}>Run task</h1>
      <div className="row" style={{ marginBottom: 14 }}>
        <span className={"chip " + task.category}>{task.category}</span>
        <span className={"chip " + task.difficulty}>{task.difficulty}</span>
      </div>

      <div className="card" style={{ marginBottom: 18 }}>
        <div className="muted mono" style={{ fontSize: 11, marginBottom: 6 }}>PROMPT</div>
        <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{task.prompt_text}</div>
      </div>

      <div className="row" style={{ marginBottom: 18 }}>
        <button className="btn-primary" onClick={run} disabled={running}>
          {running ? <>Running… <span className="spinner" /></> : "Run all models"}
        </button>
        {mode === "mock" && <span className="muted" style={{ fontSize: 13 }}>Offline mock mode — deterministic responses.</span>}
        {responses.length > 0 && !running && (
          <Link className="btn" to={`/tasks/${id}`}>Go to comparison & rating →</Link>
        )}
      </div>

      <div className="responses">
        {responses.map((r, i) => (
          <div className="card" key={r.id}>
            <div className="resp-head">
              <ModelTag name={r.model_name} index={i} />
              <span className="muted mono" style={{ fontSize: 12 }}>{r.latency_ms} ms · {r.token_count} tok</span>
            </div>
            <div className="resp-body">{r.response_text}</div>
          </div>
        ))}
        {running &&
          Array.from({ length: Math.max(0, 3 - responses.length) }).map((_, i) => (
            <div className="card" key={`ph-${i}`} style={{ opacity: 0.5 }}>
              <div className="resp-head"><span className="muted">waiting…</span><span className="spinner" /></div>
              <div className="resp-body" style={{ color: "var(--muted)" }}>Dispatching to model…</div>
            </div>
          ))}
      </div>
    </div>
  );
}
