import { useState } from "react";
import {
  Shield,
  MessageSquare,
  Factory,
  Activity,
  AlertTriangle,
  RefreshCw,
  PlusCircle,
  Database,
  Lock,
} from "lucide-react";
import { ChatInterface } from "../components/ChatInterface";
import { FactorySummaryPanel } from "../components/FactorySummaryPanel";
import { SensorsPanel } from "../components/SensorsPanel";
import { IncidentsPanel } from "../components/IncidentsPanel";
import { useOperatorDashboard } from "../hooks/useOperatorDashboard";
import { operatorApi } from "../services/api";

export default function App() {
  const {
    health,
    factorySummary,
    sensorsSummary,
    incidentsData,
    conversations,
    loadingDashboard,
    dashboardError,
    refreshAll,
  } = useOperatorDashboard();

  const [activeTab, setActiveTab] = useState("chat");
  const [activeConversationId, setActiveConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState(null);

  const handleSelectConversation = (conv) => {
    setActiveConversationId(conv.conversation_id);
    setMessages(conv.messages || []);
    setActiveTab("chat");
    setChatError(null);
  };

  const handleNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
    setChatError(null);
    setActiveTab("chat");
  };

  const handleSendMessage = async (text, categoryFilter = null) => {
    setSending(true);
    setChatError(null);
    const optimisticUser = { role: "user", content: text };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const resp = await operatorApi.sendChat(text, activeConversationId, categoryFilter);
      setActiveConversationId(resp.conversation_id);
      const assistantMsg = {
        role: "assistant",
        content: resp.answer,
        citations: resp.citations,
        tool_calls: resp.tool_calls,
        source_types: resp.source_types,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      refreshAll();
    } catch (err) {
      setChatError(err.message || "Failed to query AGNI-OPERATOR.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Control-Room Header */}
      <header className="border-b border-slate-800 bg-slate-900/80 backdrop-blur px-5 py-3">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-amber-500/40 bg-amber-500/15 text-amber-400">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-white">AGNI-OPERATOR</h1>
                <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase text-amber-300">
                  Phase 2 Advisory Console
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Industrial Safety Intelligence Layer &bull; RAG + Operational Telemetry Fixtures
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 text-xs">
            {health && (
              <>
                <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-300">
                  <Database className="h-3.5 w-3.5 text-emerald-400" />
                  Qdrant: <strong>{health.qdrant?.points_indexed ?? 0}</strong> chunks
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-300">
                  <Lock className="h-3.5 w-3.5 text-amber-400" />
                  LLM: <strong>{health.llm?.configured ? health.llm.model : "Grounded Fallback"}</strong>
                </span>
              </>
            )}
            <button
              type="button"
              onClick={refreshAll}
              disabled={loadingDashboard}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loadingDashboard ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-4 p-4 lg:flex-row">
        {/* Sidebar: Navigation + Conversation History */}
        <aside className="w-full shrink-0 space-y-4 lg:w-72">
          <nav className="rounded-2xl border border-slate-800 bg-slate-900/60 p-2 space-y-1">
            {[
              { id: "chat", label: "Operator Chat", icon: MessageSquare },
              { id: "factory", label: "Factory Summary", icon: Factory },
              { id: "sensors", label: "Sensor Knowledge", icon: Activity },
              { id: "incidents", label: "Incident Analysis", icon: AlertTriangle },
            ].map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveTab(item.id)}
                  className={`flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-xs font-medium transition ${
                    active
                      ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                      : "text-slate-300 hover:bg-slate-800/70"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* Conversation History */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-3">
            <div className="mb-2.5 flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Session History
              </h2>
              <button
                type="button"
                onClick={handleNewChat}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2 py-1 text-[11px] font-medium text-amber-300 hover:bg-slate-700"
              >
                <PlusCircle className="h-3 w-3" />
                New
              </button>
            </div>
            <div className="max-h-72 space-y-1.5 overflow-y-auto">
              {conversations.length === 0 ? (
                <p className="text-xs text-slate-500">No saved conversations yet.</p>
              ) : (
                conversations.map((c) => (
                  <button
                    key={c.conversation_id}
                    type="button"
                    onClick={() => handleSelectConversation(c)}
                    className={`w-full rounded-lg border p-2 text-left text-xs transition ${
                      activeConversationId === c.conversation_id
                        ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
                        : "border-slate-800 bg-slate-950/60 text-slate-300 hover:border-slate-700"
                    }`}
                  >
                    <div className="truncate font-medium">{c.title}</div>
                    <div className="mt-0.5 text-[10px] text-slate-500">
                      {c.message_count} messages
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </aside>

        {/* Active Panel */}
        <main className="min-w-0 flex-1">
          {dashboardError && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
              Backend connection notice: {dashboardError}
            </div>
          )}

          {activeTab === "chat" && (
            <div className="h-[calc(100vh-140px)] min-h-[540px]">
              <ChatInterface
                messages={messages}
                onSendMessage={handleSendMessage}
                sending={sending}
                error={chatError}
                activeConversationId={activeConversationId}
              />
            </div>
          )}

          {activeTab === "factory" && <FactorySummaryPanel summary={factorySummary} />}
          {activeTab === "sensors" && <SensorsPanel sensorsData={sensorsSummary} />}
          {activeTab === "incidents" && <IncidentsPanel incidentsData={incidentsData} />}
        </main>
      </div>
    </div>
  );
}
