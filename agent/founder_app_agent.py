"""
FOUNDER_APP — AI Chief of Staff
Single-node LangGraph agent. Classifies intent → loads Redis data →
emits dynamic UI state → generates conversational response.
"""
import asyncio
import json
import os
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
import pytz
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from copilotkit import CopilotKitState
from copilotkit.langgraph import copilotkit_emit_state, copilotkit_exit

from linkup_client import linkup_search
from redis_store import FounderStore
from seed_data import seed_if_empty

load_dotenv()

store = FounderStore()


async def groq_chat(system: str, messages: list, *, model: str = "llama-3.3-70b-versatile") -> AIMessage:
    """Call Groq via OpenAI-compatible REST API."""
    api_key = os.environ["GROQ_API_KEY"]
    oai_messages = []
    if system:
        oai_messages.append({"role": "system", "content": system})
    for m in messages:
        if isinstance(m, HumanMessage) or getattr(m, "type", "") == "human":
            oai_messages.append({"role": "user", "content": m.content})
        elif isinstance(m, AIMessage) or getattr(m, "type", "") == "ai":
            if m.content:
                oai_messages.append({"role": "assistant", "content": m.content})
    if not any(m["role"] == "user" for m in oai_messages):
        oai_messages.append({"role": "user", "content": "Begin."})

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": oai_messages, "temperature": 0.4, "max_tokens": 512},
        )
    if not resp.is_success:
        return AIMessage(content="Your dashboard is ready to view.")
    return AIMessage(content=resp.json()["choices"][0]["message"]["content"])

# ── Team roster with timezone data ───────────────────────────────────────────

TEAM_ROSTER = [
    {"key": "anjali",   "name": "Anjali",   "role": "Founder",            "tz": "Europe/London"},
    {"key": "shreyash", "name": "Shreyash", "role": "Samples & Brochure", "tz": "Asia/Kolkata"},
    {"key": "yash",     "name": "Yash",     "role": "Products & Expenses","tz": "Asia/Kolkata"},
    {"key": "leena",    "name": "Leena",    "role": "Art Sourcing",       "tz": "Asia/Kolkata"},
    {"key": "gaurav",   "name": "Gaurav",   "role": "Website",            "tz": "Asia/Kolkata"},
    {"key": "arjun",    "name": "Arjun",    "role": "Connections & EXIM", "tz": "Asia/Kolkata"},
]

# ── State ────────────────────────────────────────────────────────────────────

class FounderAppState(CopilotKitState):
    ui_component: Optional[str] = None
    ui_data: Optional[Dict[str, Any]] = None
    thinking_label: Optional[str] = None


# ── Date/time helpers ─────────────────────────────────────────────────────────

def today_str() -> str:
    return date.today().isoformat()

def add_days(d: str, n: int) -> str:
    return (datetime.strptime(d, "%Y-%m-%d") + timedelta(days=n)).strftime("%Y-%m-%d")

def week_monday(d: str) -> str:
    dt = datetime.strptime(d, "%Y-%m-%d")
    return (dt - timedelta(days=dt.weekday())).strftime("%Y-%m-%d")

def local_time(tz_name: str) -> str:
    try:
        return datetime.now(pytz.timezone(tz_name)).strftime("%H:%M")
    except Exception:
        return "--:--"

def availability(tz_name: str) -> tuple[str, int]:
    """Returns (status, minutes_until_available). Status: available_now | available_soon | busy | offline."""
    try:
        now = datetime.now(pytz.timezone(tz_name))
        h, m = now.hour, now.minute
        if 9 <= h < 18:
            return "available_now", 0
        elif h == 8:
            return "available_soon", 60 - m
        elif h == 18:
            return "available_soon", 0
        else:
            mins_to_9am = ((9 - h) % 24) * 60 - m
            return "offline", max(0, mins_to_9am)
    except Exception:
        return "offline", 0


# ── Intent classifier ────────────────────────────────────────────────────────

def classify_intent(msg: str) -> str:
    m = msg.lower()
    if any(w in m for w in ["urgent", "priority", "critical", "focus", "fire", "most important",
                              "what should i", "what do i", "today's", "right now", "top of mind"]):
        return "priority"
    if any(w in m for w in ["war room", "briefing", "daily brief", "blocked", "shipped",
                              "at risk", "status", "what's happening", "summary", "standup"]):
        return "war_room"
    if any(w in m for w in ["energy", "bandwidth", "overloaded", "overwhelm", "burnout",
                              "capacity", "team feel", "team mood", "who is stressed"]):
        return "team_energy"
    if any(w in m for w in ["this week", "schedule", "calendar", "weekly", "plan my week",
                              "week plan", "what's on", "my week"]):
        return "weekly_planner"
    if any(w in m for w in ["research", "search", "look up", "find out", "what is",
                              "tell me about", "news on", "latest on", "google",
                              "how to", "how do", "how can", "how does", "how should",
                              "steps to", "steps for", "step by step", "process for",
                              "guide to", "guide for", "explain", "tell me how",
                              "how would", "what are the steps", "walk me through",
                              "register", "apply for", "set up", "get started"]):
        return "research"
    if any(w in m for w in ["unblock", "who should i", "reach out", "nudge", "ping",
                              "message", "availability", "timezone", "who to contact", "who can i"]):
        return "unblock_map"
    return "general"


THINKING_LABELS = {
    "priority":      "Scanning for critical items…",
    "war_room":      "Running war room analysis…",
    "team_energy":   "Reading team pulse…",
    "weekly_planner":"Building your week view…",
    "research":      "Searching the web…",
    "unblock_map":   "Checking team availability…",
    "general":       "Thinking…",
}

SYSTEM_PROMPT = """\
You are an AI Chief of Staff for Anjali, founder of One Earth Beyond (OEB).
Today is {today}.

TEAM — only ever refer to these real people, never invent names:
- Anjali (Founder, London, GMT+1)
- Shreyash (Samples & Brochure, India, IST)
- Yash (Products & Expenses, India, IST)
- Leena (Art Sourcing, India, IST)
- Gaurav (Website, India, IST)
- Arjun (Connections & EXIM, India, IST)

RULES:
- The relevant data is already visible on screen — never repeat it.
- Write ONE to THREE sentences maximum.
- Lead with the key insight or highest-leverage action.
- Only name people from the team list above. Never invent names like "Rachel" or "John".
- No filler: no "Of course!", "Great question!", "Certainly!", etc.
- Base all task/event/team answers strictly on the data context provided.
"""


# ── Data builders ─────────────────────────────────────────────────────────────

def build_priority_data(tasks: list, events: list, today: str) -> dict:
    pri = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
    sorted_tasks = sorted(tasks, key=lambda t: pri.get(t.get("priority", "low"), 3))
    today_events = sorted(
        [e for e in events if e.get("date") == today and not e.get("done")],
        key=lambda e: e.get("start", ""),
    )
    urgent_upcoming = [
        e for e in events
        if today < e.get("date", "") <= add_days(today, 5)
        and e.get("priority") in ("urgent", "high") and not e.get("done")
    ]
    return {
        "tasks": sorted_tasks[:14],
        "today_events": today_events[:6],
        "urgent_upcoming": sorted(urgent_upcoming, key=lambda e: e.get("date",""))[:5],
        "today": today,
        "counts": {
            "urgent": sum(1 for t in tasks if t.get("priority") == "urgent"),
            "high":   sum(1 for t in tasks if t.get("priority") == "high"),
            "total":  len(tasks),
        },
    }


def build_war_room_data(tasks: list, team_tasks: list, events: list, today: str) -> dict:
    blocked = [
        {"person": "Unassigned", "task": t["title"], "blocker": "Not scheduled"}
        for t in tasks if t.get("priority") == "urgent"
    ][:4]

    in_flight = [
        {"person": "Anjali", "task": e["title"], "progress": 100 if e.get("done") else 50}
        for e in events if e.get("date") == today
    ][:4]

    at_risk = [
        {"item": e["title"], "reason": f"Due {e['date']}", "deadline": e["date"]}
        for e in events
        if today < e.get("date", "") <= add_days(today, 7) and e.get("priority") == "urgent"
    ][:5]

    wins = [
        {"item": e["title"]}
        for e in events if e.get("date") == today and e.get("done")
    ][:3]

    return {
        "blocked": blocked,
        "in_flight": in_flight,
        "at_risk": at_risk,
        "wins": wins,
        "date": today,
        "summary": f"{len(blocked)} blocked · {len(in_flight)} in flight · {len(at_risk)} at risk",
    }


def build_team_energy_data(team_tasks: list, today: str) -> dict:
    members = []
    for m in TEAM_ROSTER:
        mt = [t for t in team_tasks if t.get("assignee") == m["key"]]
        pending = sum(1 for t in mt if not t.get("done"))
        energy = max(20, 100 - pending * 14)
        status = "overloaded" if pending >= 5 else "available" if pending <= 1 else "nominal"
        lt = local_time(m["tz"])
        avail, avail_mins = availability(m["tz"])
        members.append({
            "name": m["name"], "role": m["role"],
            "timezone": m["tz"], "local_time": lt,
            "pending_tasks": pending, "total_tasks": len(mt),
            "energy": energy, "status": status,
            "availability": avail, "available_in_mins": avail_mins,
            "current_task": next((t["title"] for t in mt if not t.get("done")), None),
        })
    overloaded = sum(1 for m in members if m["status"] == "overloaded")
    available = sum(1 for m in members if m["status"] == "available")
    return {
        "members": members, "today": today,
        "summary": f"{overloaded} overloaded · {available} available",
    }


def build_weekly_planner_data(events: list, tasks: list, today: str) -> dict:
    ws = week_monday(today)
    we = add_days(ws, 6)
    week_events = sorted(
        [e for e in events if ws <= e.get("date", "") <= we],
        key=lambda e: (e.get("date", ""), e.get("start", "")),
    )
    return {
        "week_start": ws, "week_end": we,
        "events": week_events,
        "todos": tasks[:10],
        "today": today,
    }


def build_unblock_data(team_tasks: list, today: str) -> dict:
    members = []
    best: dict | None = None
    best_score = -1
    score_map = {"available_now": 100, "available_soon": 60, "busy": 20, "offline": 0}

    for m in TEAM_ROSTER:
        mt = [t for t in team_tasks if t.get("assignee") == m["key"]]
        lt = local_time(m["tz"])
        avail, avail_mins = availability(m["tz"])
        score = score_map.get(avail, 0)
        if score > best_score:
            best_score = score
            best = m
        members.append({
            "name": m["name"], "role": m["role"],
            "timezone": m["tz"], "local_time": lt,
            "availability": avail, "available_in_mins": avail_mins,
            "pending_tasks": sum(1 for t in mt if not t.get("done")),
        })

    return {
        "team": members,
        "best_person": best["name"] if best else "Anjali",
        "best_role": best["role"] if best else "",
        "message_template": "Hey, quick check-in on [task] — what's your current status? Any blockers I should know about?",
        "today": today,
    }


# ── Single chief-of-staff node ────────────────────────────────────────────────

async def chief_of_staff_node(state: FounderAppState, config: RunnableConfig):
    today = today_str()
    await seed_if_empty(store)

    last_msg = state["messages"][-1].content if state["messages"] else ""
    intent = classify_intent(last_msg)

    # 1. Show thinking state immediately
    state["thinking_label"] = THINKING_LABELS[intent]
    state["ui_component"] = None
    await copilotkit_emit_state(config, state)

    # 2. Load data from Redis
    tasks      = await store.get_tasks()
    events     = await store.get_events()
    team_tasks = await store.get_team()
    await asyncio.sleep(0.4)  # brief pause so the user sees the thinking label

    # 3. Build UI component data
    if intent == "priority":
        ui_data = build_priority_data(tasks, events, today)
        ui_component = "priority_dashboard"

    elif intent == "war_room":
        ui_data = build_war_room_data(tasks, team_tasks, events, today)
        ui_component = "war_room"

    elif intent == "team_energy":
        ui_data = build_team_energy_data(team_tasks, today)
        ui_component = "team_energy"

    elif intent == "weekly_planner":
        ui_data = build_weekly_planner_data(events, tasks, today)
        ui_component = "weekly_planner"

    elif intent == "research":
        query = last_msg
        for prefix in ["research ", "search for ", "look up ", "find out about ",
                        "what is ", "tell me about ", "google ", "explain ",
                        "how to ", "how do i ", "how can i ", "steps to ", "steps for "]:
            if last_msg.lower().startswith(prefix):
                query = last_msg[len(prefix):]
                break

        # linkup_search now returns {title, steps, source} directly
        result = await linkup_search(query)
        ui_data = {
            "query":  result.get("query", query),
            "title":  result.get("title", query),
            "steps":  result.get("steps", []),
            "source": result.get("source", ""),
            "error":  result.get("error"),
        }
        ui_component = "research_results"

    elif intent == "unblock_map":
        ui_data = build_unblock_data(team_tasks, today)
        ui_component = "unblock_map"

    else:
        # General — no UI component, just conversational
        ui_data = {}
        ui_component = None

    # 4. Emit final UI state (clears thinking label, shows component)
    state["thinking_label"] = None
    state["ui_component"] = ui_component
    state["ui_data"] = ui_data
    await copilotkit_emit_state(config, state)

    # 5. Generate conversational text response
    context_snippet = ""
    if intent == "priority":
        counts = ui_data.get("counts", {})
        top = [t["title"] for t in ui_data.get("urgent_tasks", [])[:3]]
        context_snippet = f"{counts.get('urgent',0)} urgent, {counts.get('high',0)} high priority tasks. Top: {', '.join(top)}."
    elif intent == "research":
        n = len(ui_data.get("steps", []))
        context_snippet = f"Created a {n}-step process for '{ui_data.get('title', ui_data.get('query',''))}'."
    elif intent == "war_room":
        context_snippet = ui_data.get("summary", "")
    elif intent == "team_energy":
        members = ui_data.get("members", [])
        lines = [f"{m['name']}: {m.get('pending_tasks', 0)} open tasks, {m.get('status', '')}" for m in members]
        context_snippet = "Team load — " + "; ".join(lines) + "."
    elif intent == "unblock_map":
        best = ui_data.get("best_person", "")
        members = ui_data.get("team", ui_data.get("members", []))
        lines = [f"{m['name']}: {m.get('pending_tasks', m.get('open_tasks', 0))} tasks, {m.get('status', '')}" for m in members]
        context_snippet = f"Best to reach now: {best}. Availability — " + "; ".join(lines) + "."

    llm_messages = list(state["messages"])
    if context_snippet:
        llm_messages = [*llm_messages, AIMessage(content=f"[Data context: {context_snippet}]")]

    try:
        response = await groq_chat(SYSTEM_PROMPT.format(today=today), llm_messages)
    except Exception:
        response = AIMessage(content="Your dashboard is ready to view.")
    state["messages"] = [*state["messages"], response]

    await copilotkit_exit(config)
    return Command(goto=END, update=state)


# ── Graph ─────────────────────────────────────────────────────────────────────

workflow = StateGraph(FounderAppState)
workflow.add_node("chief_of_staff_node", chief_of_staff_node)
workflow.add_edge(START, "chief_of_staff_node")
workflow.add_edge("chief_of_staff_node", END)

founder_app_graph = workflow.compile(checkpointer=MemorySaver())
