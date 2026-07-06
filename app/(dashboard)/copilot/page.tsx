"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  Bot,
  Send,
  Sparkles,
  History,
  MessageSquare,
  ShieldCheck,
  Database,
  Clock3,
  RefreshCw,
  ArrowRight,
  Users,
  Workflow,
  Package,
  Truck,
  AlertTriangle,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import {
  executiveCopilotService,
  type CopilotHistoryTurn,
  type CopilotSource,
  type CopilotSuggestion,
  type CopilotChatResponse,
} from "@/services/executiveCopilotService";
import { cn } from "@/lib/utils";

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
  confidence?: number;
  sources?: CopilotSource[];
  intent?: string;
  createdAt: string;
};

function ConfidencePill({ value }: { value: number }) {
  const label = value >= 0.85 ? "Strong" : value >= 0.65 ? "Moderate" : "Review";
  const color = value >= 0.85
    ? "text-emerald-400 border-emerald-500/20 bg-emerald-500/10"
    : value >= 0.65
      ? "text-sky-400 border-sky-500/20 bg-sky-500/10"
      : "text-amber-400 border-amber-500/20 bg-amber-500/10";

  return (
    <div className={cn("inline-flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-semibold", color)}>
      <ShieldCheck className="w-3.5 h-3.5" />
      Confidence {Math.round(value * 100)}% · {label}
    </div>
  );
}

function SourceCard({ source }: { source: CopilotSource }) {
  const icon =
    source.source_type === "workflow_log"
      ? Workflow
      : source.source_type === "inventory"
        ? Package
        : source.source_type === "supplier_reply"
          ? Truck
          : source.source_type === "customer_response"
            ? Users
            : source.source_type === "agent_execution"
              ? Database
              : MessageSquare;

  const Icon = icon;

  return (
    <div className="rounded-xl border border-white/5 bg-white/[0.03] p-3 transition-all hover:border-white/10">
      <div className="flex items-start gap-3">
        <div className="p-2 rounded-lg bg-white/5 text-indigo-300 shrink-0">
          <Icon className="w-4 h-4" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-xs font-semibold text-foreground truncate">{source.title}</p>
          <p className="text-[11px] text-muted-foreground mt-1 leading-relaxed">{source.summary}</p>
        </div>
      </div>
    </div>
  );
}

function HistoryItem({ turn }: { turn: CopilotHistoryTurn }) {
  return (
    <div className="rounded-xl border border-white/5 bg-white/[0.02] p-3 space-y-2">
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold text-foreground truncate">{turn.question}</p>
          <p className="text-[11px] text-muted-foreground mt-0.5">{turn.intent.replace(/_/g, " ")}</p>
        </div>
        <span className="text-[10px] px-2 py-0.5 rounded-full border border-white/10 text-muted-foreground whitespace-nowrap">
          {(turn.confidence * 100).toFixed(0)}%
        </span>
      </div>
      <p className="text-xs text-muted-foreground leading-relaxed line-clamp-3">{turn.answer}</p>
    </div>
  );
}

export default function ExecutiveCopilotPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Ask me about today’s operations, failed workflows, procurement decisions, supplier delays, approvals, or inventory pressure.",
      confidence: 1,
      createdAt: new Date().toISOString(),
      intent: "today_summary",
    },
  ]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [history, setHistory] = useState<CopilotHistoryTurn[]>([]);
  const [suggestions, setSuggestions] = useState<CopilotSuggestion[]>([]);
  const [lastSources, setLastSources] = useState<CopilotSource[]>([]);
  const [lastConfidence, setLastConfidence] = useState<number>(1);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const activeConversation = useMemo(() => conversationId ?? "New session", [conversationId]);

  const scrollToBottom = () => {
    requestAnimationFrame(() => {
      scrollRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    });
  };

  const loadPanelData = async () => {
    setBootstrapping(true);
    try {
      const [hist, sugg] = await Promise.all([
        executiveCopilotService.getHistory(8),
        executiveCopilotService.getSuggestions(),
      ]);
      setHistory(hist.items);
      setSuggestions(sugg);
    } catch (err) {
      console.error(err);
    } finally {
      setBootstrapping(false);
    }
  };

  useEffect(() => {
    loadPanelData();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages.length]);

  const handleAsk = async (prompt?: string) => {
    const nextQuestion = (prompt ?? question).trim();
    if (!nextQuestion || loading) return;

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      text: nextQuestion,
      createdAt: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setQuestion("");
    setLoading(true);

    try {
      const response: CopilotChatResponse = await executiveCopilotService.chat({
        question: nextQuestion,
        conversation_id: conversationId ?? undefined,
        limit: 5,
      });

      setConversationId(response.conversation_id);
      setLastSources(response.sources);
      setLastConfidence(response.confidence);
      setMessages((prev) => [
        ...prev,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          text: response.answer,
          confidence: response.confidence,
          sources: response.sources,
          intent: response.intent,
          createdAt: response.timestamp,
        },
      ]);

      setSuggestions(response.suggestions);
      const refreshed = await executiveCopilotService.getHistory(8);
      setHistory(refreshed.items);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `error-${Date.now()}`,
          role: "assistant",
          text: err?.message || "Executive Copilot could not answer that question.",
          confidence: 0,
          createdAt: new Date().toISOString(),
          intent: "error",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Executive Copilot"
        description="A natural-language operations assistant that explains what happened, why it happened, and what to do next."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Executive Copilot" }]}
        actions={
          <button
            onClick={loadPanelData}
            className="flex items-center gap-2 px-3 h-9 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        }
      />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <section className="xl:col-span-7 glass rounded-2xl border border-white/5 shadow-[var(--shadow-md)] overflow-hidden flex flex-col min-h-[72vh]">
          <div className="p-5 border-b border-white/5 bg-gradient-to-r from-indigo-500/10 via-transparent to-cyan-500/10">
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div>
                <div className="flex items-center gap-2 text-indigo-300 mb-2 text-xs font-semibold uppercase tracking-[0.24em]">
                  <Sparkles className="w-3.5 h-3.5" />
                  Live operations conversation
                </div>
                <h2 className="text-lg font-semibold text-foreground">Executive Copilot</h2>
                <p className="text-sm text-muted-foreground mt-1 max-w-2xl">
                  Ask plain-English questions about workflows, approvals, procurement, suppliers, inventory, or operational risk.
                </p>
              </div>
              <div className="flex flex-col items-end gap-2">
                <span className="text-xs px-3 py-1.5 rounded-full border border-white/10 bg-white/5 text-muted-foreground">
                  {activeConversation}
                </span>
                <ConfidencePill value={lastConfidence} />
              </div>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={cn(
                  "flex",
                  message.role === "user" ? "justify-end" : "justify-start"
                )}
              >
                <div
                  className={cn(
                    "max-w-[85%] rounded-2xl px-4 py-3 border",
                    message.role === "user"
                      ? "bg-indigo-500/15 border-indigo-500/20 text-foreground"
                      : "bg-white/[0.03] border-white/5 text-foreground"
                  )}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <div className={cn(
                      "w-7 h-7 rounded-full flex items-center justify-center shrink-0",
                      message.role === "user"
                        ? "bg-indigo-500/20 text-indigo-300"
                        : "bg-emerald-500/15 text-emerald-300"
                    )}>
                      {message.role === "user" ? <MessageSquare className="w-3.5 h-3.5" /> : <Bot className="w-3.5 h-3.5" />}
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold leading-none">
                        {message.role === "user" ? "You" : "Executive Copilot"}
                      </p>
                      <p className="text-[11px] text-muted-foreground mt-1">
                        {new Date(message.createdAt).toLocaleString()}
                      </p>
                    </div>
                  </div>

                  <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.text}</p>

                  {message.role === "assistant" && message.confidence !== undefined && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                      <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">
                        {message.intent?.replace(/_/g, " ")}
                      </span>
                      <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">
                        {(message.confidence * 100).toFixed(0)}% confidence
                      </span>
                      <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">
                        {message.sources?.length ?? 0} sources
                      </span>
                    </div>
                  )}
                </div>
              </div>
            ))}
            <div ref={scrollRef} />
          </div>

          <div className="border-t border-white/5 p-5 bg-white/[0.02]">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">
              {suggestions.slice(0, 4).map((suggestion) => (
                <button
                  key={suggestion.question}
                  onClick={() => handleAsk(suggestion.question)}
                  className="text-left rounded-xl border border-white/5 bg-white/[0.03] p-3 hover:border-white/10 hover:bg-white/[0.05] transition-all"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-medium text-foreground">{suggestion.question}</p>
                      <p className="text-xs text-muted-foreground mt-1">{suggestion.description}</p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-muted-foreground shrink-0" />
                  </div>
                </button>
              ))}
            </div>

            <div className="flex gap-3 items-end">
              <div className="flex-1">
                <label className="text-xs text-muted-foreground mb-2 block">Ask the copilot</label>
                <textarea
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      void handleAsk();
                    }
                  }}
                  rows={3}
                  className="w-full rounded-2xl border border-white/10 bg-black/30 px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:border-indigo-500/60 resize-none"
                  placeholder='Examples: "Why did workflows fail today?" or "What should I reorder first?"'
                />
              </div>
              <button
                onClick={() => void handleAsk()}
                disabled={loading || !question.trim()}
                className="flex items-center gap-2 h-12 px-5 rounded-2xl bg-gradient-to-r from-indigo-600 to-cyan-600 text-white font-medium hover:from-indigo-500 hover:to-cyan-500 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                {loading ? "Thinking" : "Ask"}
              </button>
            </div>
          </div>
        </section>

        <aside className="xl:col-span-5 space-y-6">
          <div className="glass rounded-2xl border border-white/5 shadow-[var(--shadow-md)] p-5">
            <div className="flex items-center gap-2 mb-4">
              <History className="w-4 h-4 text-sky-400" />
              <h3 className="font-semibold text-foreground text-sm">Conversation History</h3>
            </div>
            <div className="space-y-3 max-h-[300px] overflow-y-auto pr-1">
              {bootstrapping ? (
                <div className="text-sm text-muted-foreground flex items-center gap-2">
                  <RefreshCw className="w-4 h-4 animate-spin" /> Loading history...
                </div>
              ) : history.length > 0 ? (
                history.map((turn) => <HistoryItem key={turn.execution_id} turn={turn} />)
              ) : (
                <div className="rounded-xl border border-dashed border-white/10 p-4 text-sm text-muted-foreground">
                  No previous copilot conversations yet.
                </div>
              )}
            </div>
          </div>

          <div className="glass rounded-2xl border border-white/5 shadow-[var(--shadow-md)] p-5">
            <div className="flex items-center gap-2 mb-4">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              <h3 className="font-semibold text-foreground text-sm">Suggested Questions</h3>
            </div>
            <div className="space-y-2">
              {suggestions.length > 0 ? (
                suggestions.map((suggestion) => (
                  <button
                    key={suggestion.question}
                    onClick={() => handleAsk(suggestion.question)}
                    className="w-full text-left rounded-xl border border-white/5 bg-white/[0.03] p-3 hover:border-white/10 transition-all"
                  >
                    <p className="text-sm text-foreground">{suggestion.question}</p>
                    <p className="text-xs text-muted-foreground mt-1">{suggestion.category}</p>
                  </button>
                ))
              ) : (
                <div className="rounded-xl border border-dashed border-white/10 p-4 text-sm text-muted-foreground">
                  Suggestions will appear after the first analytics snapshot loads.
                </div>
              )}
            </div>
          </div>

          <div className="glass rounded-2xl border border-white/5 shadow-[var(--shadow-md)] p-5">
            <div className="flex items-center gap-2 mb-4">
              <Database className="w-4 h-4 text-violet-400" />
              <h3 className="font-semibold text-foreground text-sm">Sources Used</h3>
            </div>
            <div className="space-y-2 max-h-[340px] overflow-y-auto pr-1">
              {lastSources.length > 0 ? (
                lastSources.map((source, index) => <SourceCard key={`${source.source_type}-${index}`} source={source} />)
              ) : (
                <div className="rounded-xl border border-dashed border-white/10 p-4 text-sm text-muted-foreground">
                  Ask a question to see the underlying workflow, inventory, supplier, and execution records.
                </div>
              )}
            </div>
          </div>

          <div className="glass rounded-2xl border border-white/5 shadow-[var(--shadow-md)] p-5">
            <div className="flex items-center gap-2 mb-3">
              <Clock3 className="w-4 h-4 text-amber-400" />
              <h3 className="font-semibold text-foreground text-sm">Session Snapshot</h3>
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl border border-white/5 bg-white/[0.03] p-3">
                <p className="text-xs text-muted-foreground">Conversation ID</p>
                <p className="text-xs text-foreground mt-1 break-all">{activeConversation}</p>
              </div>
              <div className="rounded-xl border border-white/5 bg-white/[0.03] p-3">
                <p className="text-xs text-muted-foreground">Messages</p>
                <p className="text-lg font-semibold text-foreground mt-1">{messages.length}</p>
              </div>
              <div className="rounded-xl border border-white/5 bg-white/[0.03] p-3">
                <p className="text-xs text-muted-foreground">Sources</p>
                <p className="text-lg font-semibold text-foreground mt-1">{lastSources.length}</p>
              </div>
              <div className="rounded-xl border border-white/5 bg-white/[0.03] p-3">
                <p className="text-xs text-muted-foreground">Confidence</p>
                <p className="text-lg font-semibold text-foreground mt-1">{Math.round(lastConfidence * 100)}%</p>
              </div>
            </div>
            <div className="mt-3 p-3 rounded-xl border border-amber-500/20 bg-amber-500/10 text-xs text-amber-300 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
              The copilot is deterministic and grounded in current backend records for traceable executive answers.
            </div>
          </div>
        </aside>
      </div>
    </>
  );
}
