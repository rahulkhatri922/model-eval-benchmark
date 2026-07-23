import { useCallback, useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getComparison, runTask } from "../api/client";
import ResponseCard from "../components/ResponseCard";

export default function TaskDetail() {
  const { id } = useParams();
  const [task, setTask] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    getComparison(id)
      .then(setTask)
      .finally(() => setLoading(false));
  }, [id]);

  useEffect(() => { load(); }, [load]);

  async function run() {
    setRunning(true);
    try {
      await runTask(id);
      load();
    } finally {
      setRunning(false);
    }
  }

  if (loading) return <p className="muted"><span className="spinner" /> Loading…</p>;
  if (!task) return <div className="empty">Task not found.</div>;

  return (
    <div>
      <Link to="/" className="muted" style={{ fontSize: 13 }}>← All tasks</Link>
      <div className="row" style={{ margin: "12px 0 6px", justifyContent: "space-between" }}>
        <h1 className="page-title" style={{ margin: 0 }}>Side-by-side comparison</h1>
        <button onClick={run} disabled={running}>{running ? "Re-running…" : "Re-run models"}</button>
      </div>
      <div className="row" style={{ marginBottom: 14 }}>
        <span className={"chip " + task.category}>{task.category}</span>
        <span className={"chip " + task.difficulty}>{task.difficulty}</span>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="muted mono" style={{ fontSize: 11, marginBottom: 6 }}>PROMPT</div>
        <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{task.prompt_text}</div>
        {task.expected_output && (
          <>
            <div className="divider" />
            <div className="muted mono" style={{ fontSize: 11, marginBottom: 6 }}>EXPECTED / RUBRIC</div>
            <div className="muted" style={{ whiteSpace: "pre-wrap", lineHeight: 1.55 }}>{task.expected_output}</div>
          </>
        )}
      </div>

      {task.responses.length === 0 ? (
        <div className="empty">
          No responses yet.{" "}
          <Link to={`/tasks/${id}/run`} style={{ color: "var(--accent)" }}>Run this task →</Link>
        </div>
      ) : (
        <div className="responses">
          {task.responses.map((r, i) => (
            <ResponseCard key={r.id} response={r} index={i} onRated={load} />
          ))}
        </div>
      )}
    </div>
  );
}
