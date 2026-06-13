"use client"

import { useState } from "react"
import { useCoAgent, useCoAgentStateRender } from "@copilotkit/react-core"
import { CopilotChat } from "@copilotkit/react-ui"

// ── Types ────────────────────────────────────────────────────────────────────

interface AgentState {
  ui_component: string | null
  ui_data: Record<string, unknown> | null
  thinking_label: string | null
}

interface Task { id: string; title: string; priority: string; category: string; duration?: number; notes?: string }
interface CalEvent { id: string; date: string; start: string; end: string; title: string; category: string; priority: string; done: boolean; notes?: string }
interface TeamMember { name: string; role: string; timezone: string; local_time: string; energy: number; status: string; availability: string; available_in_mins: number; pending_tasks: number; current_task?: string }
interface SearchResult { title: string; url: string; snippet: string }

// ── Helpers ──────────────────────────────────────────────────────────────────

function fmtTime(t: string) {
  const [h, m] = t.split(":").map(Number)
  const h12 = h > 12 ? h - 12 : h === 0 ? 12 : h
  const sfx = h >= 12 ? "pm" : "am"
  return h12 + (m ? `:${String(m).padStart(2, "0")}` : "") + sfx
}

function addDays(d: string, n: number) {
  const dt = new Date(d + "T12:00:00")
  dt.setDate(dt.getDate() + n)
  return dt.toISOString().slice(0, 10)
}

function dayLabel(d: string) {
  return new Date(d + "T12:00:00").toLocaleDateString("en-GB", { weekday: "short", day: "numeric" })
}

const PRI_COLOR: Record<string, string> = {
  urgent: "#ef4444", high: "#f59e0b", medium: "#3b82f6", low: "#6b7280",
}
const CAT_COLOR: Record<string, string> = {
  work: "#f59e0b", meetings: "#3b82f6", meals: "#22c55e", events: "#8b5cf6", gym: "#14b8a6",
}
const AVAIL_LABEL: Record<string, { text: string; color: string }> = {
  available_now:  { text: "Available now",  color: "#22c55e" },
  available_soon: { text: "Available soon", color: "#f59e0b" },
  busy:           { text: "Busy",           color: "#f59e0b" },
  offline:        { text: "Offline",        color: "#6b7280" },
}

// ── Shared card shell ─────────────────────────────────────────────────────────

function Panel({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`h-full overflow-y-auto p-6 ${className}`} style={{ background: "#0c0c0f" }}>
      {children}
    </div>
  )
}

function Card({ children, className = "", style = {} }: { children: React.ReactNode; className?: string; style?: React.CSSProperties }) {
  return (
    <div className={`rounded-xl border p-4 ${className}`}
      style={{ background: "#111118", borderColor: "rgba(255,255,255,0.07)", ...style }}>
      {children}
    </div>
  )
}

function SectionHead({ title, sub }: { title: string; sub?: string }) {
  return (
    <div className="flex items-baseline justify-between mb-5">
      <h2 className="text-lg font-black tracking-tight" style={{ color: "#f1f1f3" }}>{title}</h2>
      {sub && <span className="text-xs font-medium" style={{ color: "#6b7280" }}>{sub}</span>}
    </div>
  )
}

function Badge({ label, color }: { label: string; color: string }) {
  return (
    <span className="inline-block text-xs font-bold px-2 py-0.5 rounded-md"
      style={{ background: color + "22", color }}>
      {label}
    </span>
  )
}

// ── Quick prompts (shown below chat input) ────────────────────────────────────

const QUICK_PROMPTS = [
  { label: "🔴 What's urgent?",    prompt: "What's urgent right now?" },
  { label: "⚔️ War room",          prompt: "Show war room" },
  { label: "⚡ Team energy",       prompt: "Team energy check" },
  { label: "📅 Plan my week",      prompt: "Plan my week" },
  { label: "🔔 Who to unblock?",   prompt: "Who should I unblock right now?" },
  { label: "🔍 Research",          prompt: "Research UK import duty rates for eco products" },
]

function PromptChips({ onPrompt }: { onPrompt: (p: string) => void }) {
  return (
    <div className="flex-shrink-0 px-3 py-2 flex flex-wrap gap-1.5"
      style={{ borderTop: "1px solid rgba(91,163,217,0.08)", background: "#080d14" }}>
      {QUICK_PROMPTS.map((c) => (
        <button key={c.label} onClick={() => onPrompt(c.prompt)}
          className="px-2.5 py-1 rounded-full text-xs font-medium transition-all"
          style={{ background: "#0d1a27", border: "1px solid rgba(91,163,217,0.12)", color: "#3d5a72" }}
          onMouseEnter={e => { (e.currentTarget as HTMLElement).style.borderColor = "rgba(91,163,217,0.4)"; (e.currentTarget as HTMLElement).style.color = "#5ba3d9" }}
          onMouseLeave={e => { (e.currentTarget as HTMLElement).style.borderColor = "rgba(91,163,217,0.12)"; (e.currentTarget as HTMLElement).style.color = "#3d5a72" }}>
          {c.label}
        </button>
      ))}
    </div>
  )
}

// ── Welcome panel (right side) ────────────────────────────────────────────────

const BLUE = "#5ba3d9"
const BLUE_DIM = "rgba(91,163,217,0.12)"
const BLUE_GLOW = "rgba(91,163,217,0.06)"

function WelcomePanel() {
  return (
    <div className="h-full flex flex-col items-center justify-center relative overflow-hidden"
      style={{ background: "#080d14" }}>

      {/* Radial blue glow */}
      <div className="absolute inset-0 pointer-events-none" style={{
        background: `radial-gradient(ellipse 65% 50% at 50% 52%, ${BLUE_GLOW} 0%, transparent 70%)`
      }} />

      {/* Subtle dot grid */}
      <div className="absolute inset-0 pointer-events-none" style={{
        backgroundImage: "radial-gradient(circle, rgba(91,163,217,0.07) 1px, transparent 1px)",
        backgroundSize: "32px 32px",
      }} />

      <div className="relative flex flex-col items-center text-center px-14 max-w-lg">

        {/* Logo */}
        <div className="mb-7 relative" style={{ width: 140, height: 140 }}>
          {/* fallback glow ring shown behind logo */}
          <div className="absolute inset-0 rounded-full" style={{
            background: BLUE_DIM, boxShadow: `0 0 40px 8px ${BLUE_GLOW}`
          }} />
          <img src="/logo.png" alt="Clearview"
            className="relative w-full h-full object-contain"
            style={{ filter: "drop-shadow(0 0 12px rgba(91,163,217,0.3))" }}
            onError={e => { (e.currentTarget as HTMLImageElement).style.display = "none" }}
          />
        </div>

        {/* Brand */}
        <h1 className="text-3xl font-black mb-3 tracking-tight" style={{ color: "#e8f3fb" }}>
          Clearview
        </h1>

        <p className="text-sm font-medium mb-2" style={{ color: BLUE, opacity: 0.7 }}>
          Full clarity. Zero noise.
        </p>

        <p className="text-xs leading-relaxed mb-10" style={{ color: "#2e3d4f", maxWidth: 300 }}>
          Your tasks, team, calendar and goals — connected in one place. Ask anything in the chat to bring it into view.
        </p>

        {/* Stats */}
        <div className="flex gap-3">
          {[
            { n: "6",  label: "team members" },
            { n: "14", label: "active tasks"  },
            { n: "13", label: "goals tracked" },
          ].map(s => (
            <div key={s.label} className="flex flex-col items-center px-5 py-3 rounded-xl"
              style={{ background: "#0d1a27", border: `1px solid ${BLUE_DIM}` }}>
              <span className="text-lg font-black" style={{ color: BLUE }}>{s.n}</span>
              <span className="text-xs mt-0.5" style={{ color: "#2a3a4a" }}>{s.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// ── Thinking panel ────────────────────────────────────────────────────────────

function ThinkingPanel({ label }: { label: string }) {
  return (
    <div className="h-full flex flex-col items-center justify-center gap-4"
      style={{ background: "#0c0c0f" }}>
      <div className="flex gap-1.5">
        {[0, 1, 2].map(i => (
          <div key={i} className="w-2 h-2 rounded-full animate-bounce"
            style={{ background: "#5ba3d9", animationDelay: `${i * 0.15}s` }} />
        ))}
      </div>
      <p className="text-sm font-medium" style={{ color: "#6b7280" }}>{label}</p>
    </div>
  )
}

// ── 1. Priority Dashboard ─────────────────────────────────────────────────────

function PriorityDashboard({ data }: { data: Record<string, unknown> }) {
  const tasks = (data.tasks as Task[]) || []
  const todayEvents = (data.today_events as CalEvent[]) || []
  const urgentUpcoming = (data.urgent_upcoming as CalEvent[]) || []
  const counts = (data.counts as { urgent: number; high: number; total: number }) || { urgent: 0, high: 0, total: 0 }

  return (
    <Panel>
      <SectionHead title="🔴 Priority Dashboard" sub={`${counts.total} backlog tasks`} />

      {/* Stat row */}
      <div className="grid grid-cols-3 gap-3 mb-6">
        {[
          { label: "Urgent", val: counts.urgent, color: "#ef4444" },
          { label: "High",   val: counts.high,   color: "#f59e0b" },
          { label: "Total",  val: counts.total,  color: "#6b7280" },
        ].map(s => (
          <Card key={s.label} className="text-center">
            <div className="text-3xl font-black mb-1" style={{ color: s.color }}>{s.val}</div>
            <div className="text-xs font-semibold uppercase tracking-widest" style={{ color: "#6b7280" }}>{s.label}</div>
          </Card>
        ))}
      </div>

      {/* Task grid */}
      <div className="grid gap-2 mb-6" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))" }}>
        {tasks.map(t => (
          <Card key={t.id} className="flex flex-col gap-2">
            <div className="flex items-start gap-2">
              <div className="w-1 self-stretch rounded-full flex-shrink-0 mt-0.5"
                style={{ background: PRI_COLOR[t.priority] || "#6b7280", minHeight: 16 }} />
              <div className="flex-1 min-w-0">
                <div className="text-sm font-semibold leading-snug" style={{ color: "#f1f1f3" }}>{t.title}</div>
                {t.notes && <div className="text-xs mt-0.5 line-clamp-1" style={{ color: "#6b7280" }}>{t.notes}</div>}
              </div>
            </div>
            <div className="flex items-center gap-2 pl-3">
              <Badge label={t.priority} color={PRI_COLOR[t.priority] || "#6b7280"} />
              {t.duration && <span className="text-xs" style={{ color: "#6b7280" }}>{Math.round(t.duration / 60 * 10) / 10}h</span>}
            </div>
          </Card>
        ))}
      </div>

      {/* Today + upcoming */}
      <div className="grid grid-cols-2 gap-4">
        {todayEvents.length > 0 && (
          <Card>
            <div className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: "#6b7280" }}>Today's Events</div>
            {todayEvents.map(e => (
              <div key={e.id} className="flex items-center gap-3 py-2 border-b" style={{ borderColor: "rgba(255,255,255,0.05)" }}>
                <div className="w-1.5 h-1.5 rounded-full flex-shrink-0" style={{ background: CAT_COLOR[e.category] || "#6b7280" }} />
                <div className="text-xs font-medium" style={{ color: "#f1f1f3" }}>{e.title}</div>
                <div className="ml-auto text-xs" style={{ color: "#6b7280" }}>{fmtTime(e.start)}</div>
              </div>
            ))}
          </Card>
        )}
        {urgentUpcoming.length > 0 && (
          <Card>
            <div className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: "#ef4444" }}>⚠ Coming Up</div>
            {urgentUpcoming.map(e => (
              <div key={e.id} className="flex items-center gap-3 py-2 border-b" style={{ borderColor: "rgba(255,255,255,0.05)" }}>
                <div className="flex-1 min-w-0 text-xs font-medium truncate" style={{ color: "#f1f1f3" }}>{e.title}</div>
                <div className="text-xs flex-shrink-0" style={{ color: "#ef4444" }}>{e.date.slice(5)}</div>
              </div>
            ))}
          </Card>
        )}
      </div>
    </Panel>
  )
}

// ── 2. War Room ───────────────────────────────────────────────────────────────

type WarItem = { person?: string; task?: string; blocker?: string; progress?: number; item?: string; reason?: string; deadline?: string }

function WarRoom({ data }: { data: Record<string, unknown> }) {
  const blocked    = (data.blocked    as WarItem[]) || []
  const inFlight   = (data.in_flight  as WarItem[]) || []
  const atRisk     = (data.at_risk    as WarItem[]) || []
  const wins       = (data.wins       as WarItem[]) || []
  const dateStr    = (data.date as string) || ""

  const columns = [
    { key: "blocked",   label: "🚫 Blocked",   items: blocked,  color: "#ef4444", render: (i: WarItem) => <><div className="text-xs font-semibold" style={{color:"#f1f1f3"}}>{i.task}</div><div className="text-xs mt-0.5" style={{color:"#6b7280"}}>{i.blocker}</div></> },
    { key: "in_flight", label: "🚀 In Flight",  items: inFlight, color: "#3b82f6", render: (i: WarItem) => <><div className="text-xs font-semibold" style={{color:"#f1f1f3"}}>{i.task}</div><div className="mt-1.5 h-1 rounded-full overflow-hidden" style={{background:"rgba(255,255,255,0.08)"}}><div className="h-1 rounded-full" style={{width:`${i.progress||0}%`,background:"#3b82f6"}} /></div></> },
    { key: "at_risk",   label: "⚠ At Risk",    items: atRisk,   color: "#f59e0b", render: (i: WarItem) => <><div className="text-xs font-semibold" style={{color:"#f1f1f3"}}>{i.item}</div><div className="text-xs mt-0.5" style={{color:"#f59e0b"}}>{i.reason}</div></> },
    { key: "wins",      label: "✅ Wins",        items: wins,     color: "#22c55e", render: (i: WarItem) => <div className="text-xs font-semibold" style={{color:"#f1f1f3"}}>{i.item}</div> },
  ]

  return (
    <Panel>
      <SectionHead title="⚔️ War Room" sub={dateStr} />
      <div className="grid grid-cols-4 gap-3 h-full" style={{ maxHeight: "calc(100vh - 160px)" }}>
        {columns.map(col => (
          <div key={col.key} className="flex flex-col gap-2">
            <div className="text-xs font-bold uppercase tracking-widest pb-2 border-b"
              style={{ color: col.color, borderColor: col.color + "33" }}>
              {col.label}
              <span className="ml-2 font-normal" style={{ color: "#6b7280" }}>({col.items.length})</span>
            </div>
            {col.items.length === 0
              ? <div className="text-xs py-2" style={{ color: "#3b3b4a" }}>None</div>
              : col.items.map((item, i) => (
                <Card key={i}>{col.render(item)}</Card>
              ))
            }
          </div>
        ))}
      </div>
    </Panel>
  )
}

// ── 3. Team Energy ────────────────────────────────────────────────────────────

function TeamEnergy({ data }: { data: Record<string, unknown> }) {
  const members = (data.members as TeamMember[]) || []
  const summary = data.summary as string

  const avatarColor: Record<string, string> = {
    Anjali: "#f59e0b", Shreyash: "#3b82f6", Yash: "#22c55e",
    Leena: "#8b5cf6", Gaurav: "#06b6d4", Arjun: "#ef4444",
  }
  const statusColor: Record<string, string> = {
    overloaded: "#ef4444", nominal: "#f59e0b", available: "#22c55e",
  }

  return (
    <Panel>
      <SectionHead title="⚡ Team Energy" sub={summary} />
      <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))" }}>
        {members.map(m => {
          const sc = statusColor[m.status] || "#6b7280"
          const avail = AVAIL_LABEL[m.availability] || { text: m.availability, color: "#6b7280" }
          return (
            <Card key={m.name} className="flex flex-col gap-3">
              {/* Header */}
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-full flex items-center justify-center text-sm font-black flex-shrink-0"
                  style={{ background: avatarColor[m.name] || "#6b7280", color: "#000" }}>
                  {m.name[0]}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-bold" style={{ color: "#f1f1f3" }}>{m.name}</div>
                  <div className="text-xs truncate" style={{ color: "#6b7280" }}>{m.role}</div>
                </div>
                <div className="text-xs font-semibold px-2 py-0.5 rounded-full"
                  style={{ background: sc + "22", color: sc }}>
                  {m.status}
                </div>
              </div>

              {/* Energy bar */}
              <div>
                <div className="flex justify-between text-xs mb-1.5" style={{ color: "#6b7280" }}>
                  <span>Energy</span><span style={{ color: sc }}>{m.energy}%</span>
                </div>
                <div className="h-1.5 rounded-full overflow-hidden" style={{ background: "rgba(255,255,255,0.06)" }}>
                  <div className="h-1.5 rounded-full transition-all"
                    style={{ width: `${m.energy}%`, background: sc }} />
                </div>
              </div>

              {/* Meta */}
              <div className="flex items-center justify-between text-xs" style={{ color: "#6b7280" }}>
                <span style={{ color: avail.color }}>● {avail.text}</span>
                <span>{m.local_time} {m.timezone.split("/")[1]?.replace("_", " ")}</span>
              </div>

              {m.current_task && (
                <div className="text-xs rounded-lg px-2.5 py-1.5 truncate"
                  style={{ background: "rgba(255,255,255,0.04)", color: "#a1a1b5" }}>
                  ↳ {m.current_task}
                </div>
              )}

              <div className="text-xs" style={{ color: "#6b7280" }}>
                {m.pending_tasks} pending task{m.pending_tasks !== 1 ? "s" : ""}
              </div>
            </Card>
          )
        })}
      </div>
    </Panel>
  )
}

// ── 4. Weekly Planner ─────────────────────────────────────────────────────────

function WeeklyPlanner({ data }: { data: Record<string, unknown> }) {
  const weekStart  = (data.week_start as string) || ""
  const events     = (data.events as CalEvent[]) || []
  const todos      = (data.todos as Task[]) || []
  const today      = (data.today as string) || ""

  const days = Array.from({ length: 7 }, (_, i) => addDays(weekStart, i))

  return (
    <Panel>
      <SectionHead title="📅 Weekly Planner" sub={`${dayLabel(weekStart)} – ${dayLabel(addDays(weekStart, 6))}`} />
      <div className="grid gap-2" style={{ gridTemplateColumns: "repeat(7, 1fr)" }}>
        {days.map(d => {
          const isToday = d === today
          const dayEvs = events.filter(e => e.date === d).sort((a, b) => a.start.localeCompare(b.start))
          return (
            <div key={d} className="rounded-xl overflow-hidden"
              style={{ border: `1px solid ${isToday ? "#f59e0b44" : "rgba(255,255,255,0.07)"}`, background: isToday ? "#1a1200" : "#111118" }}>
              <div className="px-3 py-2 border-b"
                style={{ borderColor: "rgba(255,255,255,0.06)", background: isToday ? "#f59e0b12" : "transparent" }}>
                <div className="text-xs font-bold uppercase tracking-widest"
                  style={{ color: isToday ? "#f59e0b" : "#6b7280" }}>
                  {new Date(d + "T12:00:00").toLocaleDateString("en-GB", { weekday: "short" })}
                </div>
                <div className="text-xl font-black leading-none mt-0.5"
                  style={{ color: isToday ? "#f59e0b" : "#f1f1f3" }}>
                  {parseInt(d.slice(8))}
                </div>
              </div>
              <div className="p-2 flex flex-col gap-1.5">
                {dayEvs.length === 0
                  ? <div className="text-xs py-1" style={{ color: "#3b3b4a" }}>—</div>
                  : dayEvs.map(e => (
                    <div key={e.id} className="rounded-lg px-2 py-1.5 text-xs"
                      style={{ background: (CAT_COLOR[e.category] || "#6b7280") + "22", borderLeft: `2px solid ${CAT_COLOR[e.category] || "#6b7280"}` }}>
                      <div className="font-semibold truncate" style={{ color: "#f1f1f3" }}>{e.title}</div>
                      <div style={{ color: "#6b7280" }}>{fmtTime(e.start)}</div>
                    </div>
                  ))
                }
              </div>
            </div>
          )
        })}
      </div>

      {todos.length > 0 && (
        <div className="mt-5">
          <div className="text-xs font-bold uppercase tracking-widest mb-3" style={{ color: "#6b7280" }}>Unscheduled Backlog</div>
          <div className="flex flex-wrap gap-2">
            {todos.slice(0, 8).map(t => (
              <div key={t.id} className="flex items-center gap-2 px-3 py-1.5 rounded-full text-xs"
                style={{ background: "#1a1a24", border: "1px solid rgba(255,255,255,0.07)", color: "#a1a1b5" }}>
                <div className="w-1.5 h-1.5 rounded-full" style={{ background: PRI_COLOR[t.priority] || "#6b7280" }} />
                {t.title}
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  )
}

// ── 5. Research Results ───────────────────────────────────────────────────────

interface ProcessStep { number: number; title: string; description: string }

function ResearchResults({ data }: { data: Record<string, unknown> }) {
  const query  = (data.query as string) || ""
  const title  = (data.title as string) || query
  const steps  = (data.steps as ProcessStep[]) || []
  const source = (data.source as string) || ""
  const error  = data.error as string | undefined

  return (
    <Panel>
      <div className="flex items-start justify-between mb-4">
        <div>
          <div className="text-xs font-semibold tracking-widest uppercase mb-1" style={{ color: "#f59e0b" }}>
            Step-by-Step Process
          </div>
          <div className="text-base font-bold" style={{ color: "#f1f1f3" }}>{title}</div>
        </div>
        {source && (
          <span className="text-xs px-2 py-0.5 rounded-full mt-1 shrink-0" style={{ background: "#1e1e2e", color: "#6b7280", border: "1px solid #2a2a3e" }}>
            via {source}
          </span>
        )}
      </div>

      {error && !steps.length && (
        <Card><div className="text-sm" style={{ color: "#ef4444" }}>⚠ {error}</div></Card>
      )}

      {steps.length > 0 && (
        <div className="flex flex-col">
          {steps.map((step, i) => (
            <div key={i} className="flex gap-3">
              {/* Left: number + connector line */}
              <div className="flex flex-col items-center">
                <div className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold shrink-0"
                  style={{ background: "#f59e0b", color: "#0c0c0f" }}>
                  {step.number}
                </div>
                {i < steps.length - 1 && (
                  <div className="w-px flex-1 my-1" style={{ background: "#2a2a3e", minHeight: "24px" }} />
                )}
              </div>
              {/* Right: content box */}
              <div className={`flex-1 pb-5 ${i === steps.length - 1 ? "" : ""}`}>
                <div className="rounded-lg p-3" style={{ background: "#111118", border: "1px solid #1e1e2e" }}>
                  <div className="text-sm font-semibold mb-1" style={{ color: "#f1f1f3" }}>{step.title}</div>
                  <div className="text-xs leading-relaxed" style={{ color: "#a1a1b5" }}>{step.description}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {!steps.length && !error && (
        <div className="text-sm" style={{ color: "#6b7280" }}>Building process flow…</div>
      )}
    </Panel>
  )
}

// ── 6. Unblock Map ────────────────────────────────────────────────────────────

interface UnblockMember { name: string; role: string; timezone: string; local_time: string; availability: string; available_in_mins: number; pending_tasks: number }

function UnblockMap({ data }: { data: Record<string, unknown> }) {
  const team           = (data.team as UnblockMember[]) || []
  const bestPerson     = data.best_person as string
  const msgTemplate    = (data.message_template as string) || ""
  const [copied, setCopied] = useState(false)

  const best = team.find(m => m.name === bestPerson)
  const avatarColor: Record<string, string> = {
    Anjali: "#f59e0b", Shreyash: "#3b82f6", Yash: "#22c55e",
    Leena: "#8b5cf6", Gaurav: "#06b6d4", Arjun: "#ef4444",
  }

  function copyMsg() {
    navigator.clipboard?.writeText(msgTemplate)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <Panel>
      <SectionHead title="🔔 Who to Unblock" sub="Timezone-aware availability" />

      {/* Best person hero */}
      {best && (
        <Card className="mb-5 flex items-center gap-4"
          style={{ background: "#0f1a00", borderColor: "#22c55e33" }}>
          <div className="w-12 h-12 rounded-full flex items-center justify-center text-lg font-black flex-shrink-0"
            style={{ background: avatarColor[best.name] || "#6b7280", color: "#000" }}>
            {best.name[0]}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-0.5">
              <span className="text-sm font-black" style={{ color: "#f1f1f3" }}>{best.name}</span>
              <span className="text-xs px-2 py-0.5 rounded-full font-semibold"
                style={{ background: "#22c55e22", color: "#22c55e" }}>Best to reach now</span>
            </div>
            <div className="text-xs" style={{ color: "#6b7280" }}>{best.role} · {best.local_time} local</div>
          </div>
        </Card>
      )}

      {/* Team list */}
      <div className="flex flex-col gap-2 mb-5">
        {team.map(m => {
          const avail = AVAIL_LABEL[m.availability] || { text: m.availability, color: "#6b7280" }
          return (
            <Card key={m.name} className="flex items-center gap-3">
              <div className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-black flex-shrink-0"
                style={{ background: avatarColor[m.name] || "#6b7280", color: "#000" }}>
                {m.name[0]}
              </div>
              <div className="flex-1 min-w-0">
                <span className="text-sm font-semibold" style={{ color: "#f1f1f3" }}>{m.name}</span>
                <span className="ml-2 text-xs" style={{ color: "#6b7280" }}>{m.role}</span>
              </div>
              <div className="text-xs" style={{ color: "#6b7280" }}>{m.local_time}</div>
              <div className="text-xs font-semibold" style={{ color: avail.color }}>● {avail.text}</div>
            </Card>
          )
        })}
      </div>

      {/* Message template */}
      <Card>
        <div className="flex items-center justify-between mb-2">
          <div className="text-xs font-bold uppercase tracking-widest" style={{ color: "#6b7280" }}>📋 Message Template</div>
          <button onClick={copyMsg}
            className="text-xs px-3 py-1 rounded-full font-semibold transition-all"
            style={{ background: copied ? "#22c55e22" : "#1a1a24", color: copied ? "#22c55e" : "#6b7280", border: "1px solid rgba(255,255,255,0.07)" }}>
            {copied ? "✓ Copied" : "Copy"}
          </button>
        </div>
        <div className="text-sm italic rounded-lg px-3 py-2"
          style={{ background: "rgba(255,255,255,0.03)", color: "#a1a1b5" }}>
          "{msgTemplate}"
        </div>
      </Card>
    </Panel>
  )
}

// ── Right panel router ────────────────────────────────────────────────────────

function RightPanel({ state }: { state: AgentState }) {
  if (state.thinking_label) return <ThinkingPanel label={state.thinking_label} />
  const d = (state.ui_data || {}) as Record<string, unknown>
  switch (state.ui_component) {
    case "priority_dashboard": return <PriorityDashboard data={d} />
    case "war_room":           return <WarRoom data={d} />
    case "team_energy":        return <TeamEnergy data={d} />
    case "weekly_planner":     return <WeeklyPlanner data={d} />
    case "research_results":   return <ResearchResults data={d} />
    case "unblock_map":        return <UnblockMap data={d} />
    default:                   return <WelcomePanel />
  }
}

// ── Main export ───────────────────────────────────────────────────────────────

export function FounderApp() {
  const { state: agentState } = useCoAgent<AgentState>({
    name: "FOUNDER_APP",
    initialState: { ui_component: null, ui_data: null, thinking_label: null },
  })

  // Inline loader shown in the chat stream while thinking
  useCoAgentStateRender({
    name: "FOUNDER_APP",
    render: ({ state }) => {
      if (!state.thinking_label) return null
      return (
        <div className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs"
          style={{ background: "#1a1a24", border: "1px solid rgba(255,255,255,0.07)", color: "#6b7280" }}>
          <div className="w-1.5 h-1.5 rounded-full animate-pulse" style={{ background: "#5ba3d9" }} />
          {state.thinking_label}
        </div>
      )
    },
  })

  // Allow welcome chips to inject a message into the chat
  function sendPrompt(prompt: string) {
    const input = document.querySelector<HTMLTextAreaElement>(".copilotKitInput textarea")
      || document.querySelector<HTMLInputElement>(".copilotKitInput input")
    if (input) {
      const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value")?.set
        || Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value")?.set
      nativeInputValueSetter?.call(input, prompt)
      input.dispatchEvent(new Event("input", { bubbles: true }))
      const btn = document.querySelector<HTMLButtonElement>(".copilotKitSendButton")
      setTimeout(() => btn?.click(), 50)
    }
  }

  return (
    <div className="flex flex-col" style={{ height: "100vh", background: "#080d14" }}>
      {/* Header */}
      <div className="flex items-center px-5 py-3 flex-shrink-0"
        style={{ borderBottom: "1px solid rgba(91,163,217,0.08)", background: "#080d14" }}>
        <img src="/logo.png" alt="" className="w-10 h-10 mr-3 object-contain opacity-90"
          onError={e => { (e.currentTarget as HTMLImageElement).style.display = "none" }} />
        <div className="text-sm font-black tracking-wide" style={{ color: "#e8f3fb" }}>
          Clearview
        </div>
        <div className="ml-auto flex items-center gap-3">
          <button
            title="Voice input coming soon (ElevenLabs)"
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold"
            style={{ background: "#0d1a27", border: "1px solid rgba(91,163,217,0.12)", color: "#2e3d4f", cursor: "not-allowed" }}>
            🎙 Voice
            <span className="text-xs px-1.5 py-0.5 rounded" style={{ background: "rgba(91,163,217,0.1)", color: "#5ba3d9" }}>Soon</span>
          </button>
        </div>
      </div>

      {/* Split layout */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left: Chat + prompt chips */}
        <div className="flex-shrink-0 flex flex-col overflow-hidden" style={{ width: 360, height: "100%", borderRight: "1px solid rgba(255,255,255,0.06)" }}>
          <CopilotChat
            className="flex-1 min-h-0"
            style={{ height: "100%", overflow: "hidden" }}
            labels={{
              title: "Chief of Staff",
              initial: "What needs your attention today?",
              placeholder: "What's urgent? Show war room. Research topic…",
            }}
          />
          <PromptChips onPrompt={sendPrompt} />
        </div>

        {/* Right: Dynamic component panel */}
        <div className="flex-1 overflow-hidden">
          <RightPanel state={agentState} />
        </div>
      </div>
    </div>
  )
}
