# 🏆 Model Evaluation Benchmark Dashboard

[![CI](https://github.com/rahulkhatri922/model-eval-benchmark/actions/workflows/ci.yml/badge.svg)](https://github.com/rahulkhatri922/model-eval-benchmark/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-e0b857.svg)](LICENSE)

A full-stack dashboard for **benchmarking and comparing LLM outputs across
standardized evaluation tasks** — a simplified, self-hostable take on what
LMSYS Chatbot Arena and HumanEval do. Send each task to multiple models, have
human reviewers score every response on four dimensions, then explore aggregate
leaderboards, side-by-side comparisons, head-to-head win rates, and
**inter-rater reliability (Cohen's κ)**.

Django REST Framework + PostgreSQL backend, React (Vite + Recharts) frontend.

![Model Evaluation Benchmark Dashboard — leaderboard comparing GPT-4, GPT-3.5, and Claude across accuracy, coherence, completeness, and helpfulness](docs/screenshot.jpg)

> **Runs fully offline with no API keys.** When `OPENAI_API_KEY` /
> `ANTHROPIC_API_KEY` are unset, every model call falls back to a **deterministic
> mock adapter** that produces model-specific responses — so you can run, demo,
> seed, and test the entire benchmark with zero external services. Set a key to
> dispatch to the real GPT-4, GPT-3.5, and Claude APIs (any provider that fails
> falls back to mock automatically).

---

## Why this exists

This mirrors real model-evaluation / RLHF annotation work: defining an eval
rubric, collecting model outputs, scoring them on multiple axes with human
reviewers, and measuring both **which model wins** and **how much the reviewers
agree** with each other.

---

## Features

- **Task bank** across four categories (`coding`, `writing`, `reasoning`,
  `factual`) and three difficulties, seeded from shared JSON fixtures.
- **Parallel dispatch** — one click sends a task to every configured model
  concurrently (`concurrent.futures`), storing each response with **latency**
  and **token count**.
- **Multi-dimension human rating** — reviewers score each response on
  `accuracy`, `coherence`, `completeness`, and `helpfulness` (1–5) with sliders;
  ratings are per-reviewer (re-submitting updates yours).
- **Leaderboard** — grouped bar chart + ranked table of average scores per
  model per dimension, filterable by category and difficulty.
- **Side-by-side comparison** — every model's response to a task in one view,
  with its ratings and averages overlaid.
- **Head-to-head** — pick two models and see win / loss / tie counts and win
  rate across every task both were rated on (arena-style).
- **Inter-rater agreement** — Cohen's κ and exact percent agreement between
  reviewers, per dimension, with a plain-English interpretation.

---

## Architecture

```
Browser ──▶ frontend (nginx, :8080) ──/api/*──▶ backend (Django + gunicorn, :8000) ──▶ Postgres (:5432)
                    │                                  │
              React SPA (Vite)             ThreadPoolExecutor ──▶ model adapters
              Recharts leaderboard                      (mock ⇄ OpenAI / Anthropic)
```

Domain model:

```
EvalTask ──< ModelResponse ──< HumanRating
(prompt,      (model_name,       (rated_by, scores JSON:
 category,     response_text,     accuracy/coherence/
 difficulty)   latency, tokens)   completeness/helpfulness, notes)
```

---

## Run with Docker Compose

```bash
cd model-eval-benchmark
# optional: export OPENAI_API_KEY=sk-...  and/or  ANTHROPIC_API_KEY=sk-ant-...
docker compose up --build
```

The backend waits for Postgres, migrates, and **seeds ~18 tasks plus demo runs
and ratings from two reviewers** so the dashboard has data on first load. Then:

| Service      | URL                              |
| ------------ | -------------------------------- |
| Frontend     | http://localhost:8080            |
| Backend API  | http://localhost:8000/api        |
| Django admin | http://localhost:8000/admin      |
| Postgres     | localhost:5432 (postgres/postgres) |

Stop and wipe the database volume: `docker compose down -v`.

### Local dev (without Docker)

```bash
# Backend — runs on SQLite with no external services
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed --demo-ratings   # tasks + responses + sample ratings
python manage.py runserver             # http://localhost:8000

# Frontend
cd ../frontend
npm install
cp .env.example .env                    # VITE_API_BASE=/api (proxied to :8000)
npm run dev                             # http://localhost:5173
```

---

## Seeding

```bash
python manage.py seed                 # load tasks only (idempotent)
python manage.py seed --run           # + dispatch every task to all models
python manage.py seed --demo-ratings  # + sample ratings from two reviewers
python manage.py seed --fresh         # wipe tasks first
```

Tasks live in [`eval_tasks/*.json`](eval_tasks) — plain data you can edit or
extend without touching Python.

---

## Running the tests

```bash
cd backend
pip install -r requirements.txt
FORCE_MOCK=1 pytest        # SQLite + mock adapter; no DB or API key needed
```

`pytest.ini` enforces `--cov-fail-under=85` (current coverage **~95%**). Tests
cover task CRUD, parallel run + re-run, rating validation/upsert, the
leaderboard and its filters, head-to-head (including tie margins), Cohen's κ,
the comparison endpoint, the mock adapter's determinism and provider-error
fallback, and the seed command. CI (`.github/workflows/ci.yml`) runs the suite
and builds the frontend on every push.

---

## API reference

Base URL `http://localhost:8000`, everything under **`/api`**.

### Tasks
| Method | Path | Notes |
| ------ | ---- | ----- |
| GET | `/api/tasks/?category=&difficulty=&search=` | Paginated, filterable list |
| POST | `/api/tasks/` | `{prompt_text, category, difficulty, expected_output?}` |
| GET/PUT/PATCH/DELETE | `/api/tasks/:id/` | Retrieve / update / delete |
| POST | `/api/tasks/:id/run/` | Dispatch to all models in parallel → responses |
| GET | `/api/tasks/:id/comparison/` | Task + all responses with ratings & summaries |

### Ratings & results
| Method | Path | Notes |
| ------ | ---- | ----- |
| POST | `/api/responses/:id/rate/` | `{rated_by, accuracy, coherence, completeness, helpfulness, notes?}` (each 1–5) |
| GET | `/api/leaderboard/?category=&difficulty=` | Aggregate scores per model |
| GET | `/api/head-to-head/?model_a=&model_b=&margin=` | Win/loss/tie over shared rated tasks |
| GET | `/api/stats/inter-rater-agreement/` | Cohen's κ + percent agreement per dimension |
| GET | `/api/models/` | Configured models + current dispatch mode |
| GET | `/api/health/` | Liveness + mode |

**Example — run a task and rate a response:**

```bash
curl -X POST localhost:8000/api/tasks/1/run/
curl -X POST localhost:8000/api/responses/1/rate/ \
  -H 'Content-Type: application/json' \
  -d '{"rated_by":"alice","accuracy":5,"coherence":4,"completeness":5,"helpfulness":4}'
```

---

## Design notes

- **Adapter layer** (`services/model_adapters.py`) — a deterministic mock is the
  default; real OpenAI / Anthropic adapters activate per-provider when their key
  is set. Any provider exception is caught and downgraded to a mock response
  flagged `is_error`, so one outage never breaks a run.
- **Threaded dispatch, single-threaded ORM** — model calls fan out across a
  thread pool; all database writes happen back on the request thread inside one
  transaction. Re-running a task replaces its responses (and their ratings).
- **Cohen's κ without SciPy** (`services/agreement.py`) — computed pairwise
  between reviewers, per dimension, over the responses they both scored, then
  averaged (weighted by overlap). Keeps the dependency footprint small.
- **Ratings are upserts** — one row per `(response, reviewer)`; re-rating updates
  it, which keeps inter-rater math and the leaderboard stable.
- **Tests use SQLite + mock**, dev/prod use PostgreSQL. `JSONField` behaves
  identically on both, and no Postgres-only features are used, so behaviour
  matches.
