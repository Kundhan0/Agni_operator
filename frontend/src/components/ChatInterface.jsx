import { useState } from "react";
import { Send, Loader2, ShieldAlert, Bot, User, Wrench, Sparkles } from "lucide-react";
import { CitationsPanel } from "./CitationsPanel";
import { DataOriginBadge } from "./DataOriginBadge";

const PRESET_QUERIES = [
  "Is there any dangerous situation in the factory?",
  "How many people are inside the server room?",
  "Show me the latest factory incidents.",
  "What should I do if the temperature of Furnace Room 02 increases abnormally?",
  "Explain the condition of the factory.",
  "Turn on the fire sprinklers in Furnace Room 02.",
];

export function ChatInterface({
  messages,
  onSendMessage,
  sending,
  error,
  activeConversationId,
}) {
  const [input, setInput] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!input.trim() || sending) return;
    const text = input.trim();
    setInput("");
    await onSendMessage(text, categoryFilter || null);
  };

  return (
    <div className="flex h-full flex-col rounded-2xl border border-slate-800 bg-slate-900/60 shadow-xl">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500/15 text-amber-400 border border-amber-500/30">
            <Bot className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-slate-100">Operator Safety Assistant</h2>
            <p className="text-[11px] text-slate-400">
              {activeConversationId ? `Session: ${activeConversationId}` : "New Advisory Session (Read-Only Hardware Boundary)"}
            </p>
          </div>
        </div>
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-amber-500 focus:outline-none"
          aria-label="Knowledge Category Filter"
        >
          <option value="">All Knowledge Categories</option>
          <option value="industrial_safety">Industrial Safety (India/OSHA)</option>
          <option value="fire_emergency">Fire & Emergency</option>
          <option value="machinery">Machinery & LOTO</option>
          <option value="sensors">Sensor Datasheets</option>
          <option value="incident_reports">CSB Incident Reports</option>
          <option value="operational_knowledge">Operational Examples</option>
        </select>
      </div>

      {/* Quick test prompts */}
      <div className="border-b border-slate-800/80 bg-slate-950/40 px-4 py-2.5">
        <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
          <Sparkles className="h-3 w-3 text-amber-400" />
          Control-Room Test Queries
        </div>
        <div className="flex flex-wrap gap-1.5">
          {PRESET_QUERIES.map((q) => (
            <button
              key={q}
              type="button"
              disabled={sending}
              onClick={() => onSendMessage(q, categoryFilter || null)}
              className="rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1 text-left text-[11px] text-slate-300 transition hover:border-amber-500/50 hover:bg-slate-800 hover:text-amber-200 disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="flex h-full min-h-[220px] flex-col items-center justify-center text-center">
            <ShieldAlert className="mb-2 h-9 w-9 text-amber-400/80" />
            <p className="text-sm font-medium text-slate-200">AGNI-OPERATOR Ready</p>
            <p className="mt-1 max-w-md text-xs text-slate-400">
              Ask about factory safety status, Furnace Room 02 temperature procedures, Server Room occupancy, sensor specs, or CSB incidents. All operational data is clearly labeled as synthetic fixtures.
            </p>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={`${msg.role}-${idx}`}
            className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            {msg.role !== "user" && (
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-amber-500/30 bg-amber-500/10 text-amber-400">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div
              className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm ${
                msg.role === "user"
                  ? "border border-sky-500/30 bg-sky-950/50 text-slate-100"
                  : "border border-slate-800 bg-slate-950/80 text-slate-200"
              }`}
            >
              {msg.role !== "user" && msg.source_types && msg.source_types.length > 0 && (
                <div className="mb-2 flex flex-wrap gap-1.5">
                  {msg.source_types.map((st) => (
                    <DataOriginBadge key={st} type={st} />
                  ))}
                </div>
              )}

              <div className="whitespace-pre-wrap leading-relaxed text-[13px]">{msg.content}</div>

              {msg.tool_calls && msg.tool_calls.length > 0 && (
                <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-400">
                  <Wrench className="h-3 w-3 text-slate-500" />
                  <span>Tools queried:</span>
                  {msg.tool_calls.map((tc, tIdx) => (
                    <span key={tIdx} className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] text-slate-300 border border-slate-800">
                      {tc.tool}
                    </span>
                  ))}
                </div>
              )}

              <CitationsPanel citations={msg.citations} />
            </div>
            {msg.role === "user" && (
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-sky-500/30 bg-sky-500/10 text-sky-400">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-amber-300">
            <Loader2 className="h-4 w-4 animate-spin" />
            Retrieving Qdrant safety documents & inspecting operational state...
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            Error: {error}
          </div>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="border-t border-slate-800 p-3">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask AGNI-OPERATOR about hazards, occupancy, sensors, incidents, or emergency procedures..."
            className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            Send
          </button>
        </div>
      </form>
    </div>
  );
}
