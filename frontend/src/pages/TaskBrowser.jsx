import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listTasks, createTask } from "../api/client";

const CATEGORIES = ["coding", "writing", "reasoning", "factual"];
const DIFFICULTIES = ["easy", "medium", "hard"];

export default function TaskBrowser() {
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [search, setSearch] = useState("");
  const [showNew, setShowNew] = useState(false);

  function load() {
    setLoading(true);
    const params = {};
    if (category) params.category = category;
    if (difficulty) params.difficulty = difficulty;
    if (search) params.search = search;
    listTasks(params)
      .then((d) => setTasks(d.results || d))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    const t = setTimeout(load, 200);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, difficulty, search]);

  return (
    <div>
      <h1 className="page-title">Evaluation tasks</h1>
      <p className="page-sub">
        Standardized prompts across coding, writing, reasoning, and factual recall. Run one against
        every model, then rate the responses.
      </p>

      <div className="row" style={{ marginBottom: 18 }}>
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
        <label className="field" style={{ flex: 1, minWidth: 180 }}>
          Search
          <input type="text" value={search} placeholder="Search prompts…" onChange={(e) => setSearch(e.target.value)} />
        </label>
        <button style={{ alignSelf: "flex-end" }} onClick={() => setShowNew((s) => !s)}>
          {showNew ? "Cancel" : "+ New task"}
        </button>
      </div>

      {showNew && <NewTaskForm onCreated={() => { setShowNew(false); load(); }} />}

      {loading ? (
        <p className="muted"><span className="spinner" /> Loading…</p>
      ) : tasks.length === 0 ? (
        <div className="empty">No tasks match these filters.</div>
      ) : (
        <div className="grid">
          {tasks.map((t) => (
            <div className="task-item" key={t.id}>
              <span className={"chip " + t.category}>{t.category}</span>
              <span className={"chip " + t.difficulty}>{t.difficulty}</span>
              <div className="prompt">
                <p>{t.prompt_text}</p>
                <span className="muted" style={{ fontSize: 12 }}>
                  {t.response_count} model response{t.response_count === 1 ? "" : "s"}
                </span>
              </div>
              <Link className="btn" to={`/tasks/${t.id}`}>Compare</Link>
              <Link className="btn btn-primary" to={`/tasks/${t.id}/run`}>Run</Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function NewTaskForm({ onCreated }) {
  const [prompt, setPrompt] = useState("");
  const [category, setCategory] = useState("coding");
  const [difficulty, setDifficulty] = useState("easy");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!prompt.trim()) return;
    setBusy(true);
    try {
      await createTask({ prompt_text: prompt, category, difficulty });
      setPrompt("");
      onCreated();
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" style={{ marginBottom: 18 }} onSubmit={submit}>
      <label className="field" style={{ marginBottom: 12 }}>
        Prompt
        <textarea rows={3} value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Write the evaluation prompt…" />
      </label>
      <div className="row">
        <label className="field">
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label className="field">
          Difficulty
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            {DIFFICULTIES.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <button className="btn-primary" style={{ alignSelf: "flex-end" }} disabled={busy}>
          {busy ? "Creating…" : "Create task"}
        </button>
      </div>
    </form>
  );
}
