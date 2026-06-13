# Clearview — AI Chief of Staff

Built at the London Hackathon by One Earth Beyond.

Clearview is a conversational AI app where every response renders a live, interactive dashboard — not just text. Ask anything in natural language and the right view appears instantly: priority tasks, war room briefing, team energy, weekly planner, web research as a step-by-step flowchart, or an unblock map.

Built on **CopilotKit + LangGraph + FastAPI + Next.js**.

---

## What's in this repo

| Path | Description |
|---|---|
| `agent/` | Python FastAPI + LangGraph AI agent |
| `frontend/` | Next.js 15 + CopilotKit frontend |
| `oeb-command-centre.html` | Original standalone OEB dashboard (open directly in browser) |

---

## Prerequisites

- Python 3.11–3.12
- [Poetry](https://python-poetry.org/docs/#installation)
- Node.js 18+ and [pnpm](https://pnpm.io/installation)
- [Redis](https://redis.io/docs/getting-started/) running on `localhost:6379`

---

## API Keys needed

| Key | Where to get it | Free tier |
|---|---|---|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) | ✅ Yes |
| `LINKUP_API_KEY` | [linkup.so](https://linkup.so) | ✅ Yes |

> Web search falls back to DuckDuckGo automatically if no Linkup key is set.

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/anjaligarad-ship-it/LONDON-HACKATHON-CLEARVIEW-.git
cd LONDON-HACKATHON-CLEARVIEW-
```

### 2. Start Redis

```bash
redis-server --daemonize yes
```

### 3. Set up the agent

```bash
cd agent
cp .env.example .env        # then edit .env with your keys
poetry install
poetry run python langgraph_server.py
```

Agent runs on **http://localhost:8000**

### 4. Set up the frontend (new terminal tab)

```bash
cd frontend
cp .env.local.example .env.local    # then edit with your keys
pnpm install
pnpm dev
```

Frontend runs on **http://localhost:3000**

---

## Environment variables

### `agent/.env`

```env
GROQ_API_KEY=your-groq-key-here
LINKUP_API_KEY=your-linkup-key-here        # optional — falls back to DuckDuckGo
REDIS_URL=redis://localhost:6379
```

### `frontend/.env.local`

```env
GROQ_API_KEY=your-groq-key-here
REMOTE_ACTION_URL=http://localhost:8000/copilotkit
```

---

## What you can ask

| You type | What appears |
|---|---|
| "What's urgent?" | Priority dashboard — tasks sorted by urgency + today's events |
| "Show war room" | 4-column board: Blocked / In Flight / At Risk / Wins |
| "Team energy check" | Per-person energy bars + timezone-aware availability |
| "Plan my week" | 7-day calendar with events + unscheduled backlog |
| "How to register for VAT UK" | Step-by-step process flowchart from live web search |
| "Who should I unblock?" | Team availability map + copyable message template |

---

## Architecture

```
Browser (localhost:3000)
├── CopilotKit chat (left panel)     ← Groq llama-3.3-70b
└── Dynamic dashboard (right panel)  ← live agent state via useCoAgent

Next.js API /api/copilotkit
    ↓
Python FastAPI (localhost:8000)
├── LangGraph single-node agent
│   ├── classify_intent()     keyword routing
│   ├── Redis                 tasks, events, team, goals
│   ├── Linkup / DuckDuckGo   web search → structured steps
│   └── Groq REST             conversational reply
└── Redis (localhost:6379)
```

---

## Tech stack

- **CopilotKit** 1.8.x — AG-UI pattern, `useCoAgent`, `copilotkit_emit_state`
- **LangGraph** — single-node `StateGraph` with `MemorySaver`
- **FastAPI + uvicorn** — agent server
- **Groq** (llama-3.3-70b-versatile) — LLM for chat + agent responses
- **Linkup SDK** — deep web search with structured output
- **Redis** — persistent memory across sessions
- **Next.js 15 + Tailwind 4** — frontend
- **pnpm** — package manager
