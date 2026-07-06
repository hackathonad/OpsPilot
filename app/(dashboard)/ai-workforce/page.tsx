"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Bot, Brain, Play, Loader2, CheckCircle2, XCircle,
  ChevronRight, Clock, Zap, Activity, BarChart3,
  User, Mail, Tag, AlertTriangle, Package, Star,
  RefreshCw, History, Cpu
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { agentService } from "@/services/agentService";
import { workflowService } from "@/services/workflowService";
import type {
  AgentInfo, AgentStats, AgentExecutionRecord, AgentRunResponse
} from "@/types/agent";
import { cn } from "@/lib/utils";

// ── Helpers ──────────────────────────────────────────────────────────────────

const PRIORITY_COLORS: Record<string, string> = {
  low: "text-emerald-400 bg-emerald-400/10 border-emerald-400/30",
  medium: "text-amber-400 bg-amber-400/10 border-amber-400/30",
  high: "text-orange-400 bg-orange-400/10 border-orange-400/30",
  urgent: "text-red-400 bg-red-400/10 border-red-400/30",
};

const INTENT_COLORS: Record<string, string> = {
  "Product Inquiry": "text-indigo-400 bg-indigo-400/10",
  "Bulk Purchase": "text-violet-400 bg-violet-400/10",
  "Stock Availability": "text-sky-400 bg-sky-400/10",
  "Order Status": "text-blue-400 bg-blue-400/10",
  "Refund Request": "text-rose-400 bg-rose-400/10",
  "Complaint": "text-red-400 bg-red-400/10",
  "Supplier Inquiry": "text-amber-400 bg-amber-400/10",
  "General Question": "text-slate-400 bg-slate-400/10",
};

const SAMPLE_EMAILS = [
  {
    label: "Bulk Order Inquiry",
    sender_name: "Ravi Patel",
    sender_email: "ravi.patel@techsolutions.in",
    subject: "Bulk order for keyboards and monitors",
    body: "Hi, we are looking to place a bulk order for 50 wireless keyboards (WK-100) and 20 monitors (MN-500) for our new office setup. Could you please let us know about availability, lead time, and any bulk discount pricing? We need them by end of this month.",
  },
  {
    label: "Low Stock Urgency",
    sender_name: "Priya Sharma",
    sender_email: "priya@startup.io",
    subject: "URGENT - Office chairs running low",
    body: "We have an urgent need for 10 ergonomic office chairs (OC-300). Our current supplier has let us down and we need delivery within 3 days. This is critical for our team expansion happening next week. Please confirm if you can fulfill this order immediately.",
  },
  {
    label: "Stock Availability Check",
    sender_name: "Anil Mehta",
    sender_email: "procurement@largeorg.com",
    subject: "Stock availability query",
    body: "Hello, could you let us know the current stock levels for Wi-Fi routers (RT-800) and HDMI cables (CB-900)? We're planning our Q3 procurement and want to ensure adequate supply. Looking at approximately 25 routers and 100 cables.",
  },
];

// ── Sub-components ────────────────────────────────────────────────────────────

function StatCard({ label, value, sub, icon: Icon, accent }: {
  label: string; value: string | number; sub?: string;
  icon: React.ElementType; accent: string;
}) {
  return (
    <div className="glass rounded-xl p-4 border border-white/5">
      <div className="flex items-center gap-2.5 mb-3">
        <div className={cn("p-2 rounded-lg", accent)}>
          <Icon className="w-3.5 h-3.5" />
        </div>
        <span className="text-xs text-muted-foreground">{label}</span>
      </div>
      <p className="text-2xl font-bold text-foreground">{value}</p>
      {sub && <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>}
    </div>
  );
}

function ExecutionRow({ exec }: { exec: AgentExecutionRecord }) {
  const out = exec.output_data as any;
  return (
    <div className="flex items-start gap-3 p-3.5 rounded-lg border border-white/5 bg-white/2 hover:border-white/10 transition-all">
      <div className="mt-0.5">
        {exec.success
          ? <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          : <XCircle className="w-4 h-4 text-red-400" />}
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          {out?.intent && (
            <span className={cn(
              "text-xs px-2 py-0.5 rounded-full",
              INTENT_COLORS[out.intent] ?? "text-slate-400 bg-slate-400/10"
            )}>
              {out.intent}
            </span>
          )}
          {out?.priority && (
            <span className={cn(
              "text-xs px-2 py-0.5 rounded-full border",
              PRIORITY_COLORS[out.priority] ?? ""
            )}>
              {out.priority}
            </span>
          )}
          {exec.confidence_score != null && (
            <span className="text-xs text-muted-foreground ml-auto">
              {(exec.confidence_score * 100).toFixed(0)}% conf
            </span>
          )}
        </div>
        {out?.summary && (
          <p className="text-xs text-muted-foreground mt-1 line-clamp-1">{out.summary}</p>
        )}
        <div className="flex items-center gap-3 mt-1.5 text-xs text-muted-foreground/60">
          <span>{exec.execution_time_ms ?? "—"}ms</span>
          <span>{exec.tokens_used} tokens</span>
          <span>{new Date(exec.created_at).toLocaleTimeString()}</span>
          {out?.next_agent && (
            <span className="flex items-center gap-1">
              <ChevronRight className="w-3 h-3" />{out.next_agent}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

function AnalysisResult({ result }: { result: AgentRunResponse }) {
  const { data } = result;
  return (
    <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
      {/* Status header */}
      <div className={cn(
        "flex items-center gap-2.5 p-3 rounded-lg border",
        result.success
          ? "border-emerald-500/30 bg-emerald-500/10"
          : "border-red-500/30 bg-red-500/10"
      )}>
        {result.success
          ? <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          : <XCircle className="w-4 h-4 text-red-400" />}
        <span className={cn("text-sm font-medium", result.success ? "text-emerald-400" : "text-red-400")}>
          {result.success ? "Analysis Complete" : "Analysis Failed"}
        </span>
        <span className="text-xs text-muted-foreground ml-auto">
          {result.execution_time_ms}ms · {result.tokens_used} tokens · {result.model_used}
        </span>
      </div>

      {result.success && data && (
        <div className="grid grid-cols-2 gap-3">
          {/* Intent */}
          <div className="col-span-2 p-3 rounded-lg bg-white/3 border border-white/5">
            <p className="text-xs text-muted-foreground mb-1">Intent Detected</p>
            <div className="flex items-center gap-2">
              <span className={cn(
                "text-sm font-medium px-2.5 py-1 rounded-full",
                INTENT_COLORS[data.intent] ?? "text-slate-400 bg-slate-400/10"
              )}>
                {data.intent}
              </span>
              <span className={cn(
                "text-xs px-2 py-0.5 rounded-full border font-medium",
                PRIORITY_COLORS[data.priority] ?? ""
              )}>
                {data.priority} priority
              </span>
              <span className="text-xs text-muted-foreground ml-auto flex items-center gap-1">
                <Star className="w-3 h-3" />
                {(data.confidence * 100).toFixed(0)}% confidence
              </span>
            </div>
          </div>

          {/* Customer */}
          <div className="p-3 rounded-lg bg-white/3 border border-white/5">
            <p className="text-xs text-muted-foreground mb-1.5 flex items-center gap-1.5">
              <User className="w-3 h-3" />Customer
            </p>
            <p className="text-sm font-medium text-foreground">{data.customer_name}</p>
            <p className="text-xs text-indigo-400">{data.email}</p>
          </div>

          {/* Next Agent */}
          <div className="p-3 rounded-lg bg-white/3 border border-white/5">
            <p className="text-xs text-muted-foreground mb-1.5 flex items-center gap-1.5">
              <ChevronRight className="w-3 h-3" />Routes To
            </p>
            <p className="text-sm font-medium text-violet-400">{data.next_agent}</p>
            <p className="text-xs text-muted-foreground">Sentiment: {data.sentiment ?? "—"}</p>
          </div>

          {/* Products */}
          {data.products && data.products.length > 0 && (
            <div className="col-span-2 p-3 rounded-lg bg-white/3 border border-white/5">
              <p className="text-xs text-muted-foreground mb-2 flex items-center gap-1.5">
                <Package className="w-3 h-3" />Products Identified
              </p>
              <div className="flex flex-wrap gap-2">
                {data.products.map((p, i) => (
                  <span key={i} className="flex items-center gap-1.5 text-xs px-2 py-1 rounded-lg bg-indigo-500/10 border border-indigo-500/20 text-indigo-300">
                    {p}
                    {data.quantities[i] && data.quantities[i] > 0 && (
                      <span className="text-indigo-400/60">×{data.quantities[i]}</span>
                    )}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Summary */}
          <div className="col-span-2 p-3 rounded-lg bg-white/3 border border-white/5">
            <p className="text-xs text-muted-foreground mb-1">AI Summary</p>
            <p className="text-sm text-foreground/90 leading-relaxed">{data.summary}</p>
          </div>
        </div>
      )}

      {!result.success && result.error && (
        <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20">
          <p className="text-xs text-red-400">{result.error}</p>
        </div>
      )}
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────

const CANONICAL_AGENTS = [
  {
    type: "supervisor",
    name: "Supervisor Agent",
    role: "Workforce Orchestrator",
    description: "Orchestrates all sub-agents, manages workflow state transitions, logs execution timing, and handles retries.",
    icon: Brain,
    color: "bg-emerald-500/15 text-emerald-400"
  },
  {
    type: "customer_intelligence",
    name: "Customer Intelligence Agent",
    role: "Email Analyst & Intent Classifier",
    description: "Analyses incoming customer emails using an LLM to extract structured intent, priority, product mentions, and quantities.",
    icon: Bot,
    color: "bg-indigo-500/15 text-indigo-400"
  },
  {
    type: "inventory",
    name: "Inventory Intelligence Agent",
    role: "Stock Coordinator & Allocator",
    description: "Monitors stock levels, checks availability, reserves inventory for orders, and flags items requiring procurement.",
    icon: Package,
    color: "bg-amber-500/15 text-amber-400"
  },
  {
    type: "procurement",
    name: "Procurement Agent",
    role: "Purchasing Assistant",
    description: "Selects best suppliers based on reliability and lead time, and drafts purchase orders for low-stock items.",
    icon: RefreshCw,
    color: "bg-violet-500/15 text-violet-400"
  },
  {
    type: "approval",
    name: "Approval Agent",
    role: "Compliance & Risk Validator",
    description: "Validates PO fields and compliance, auto-approves small POs, and escalates larger orders for manual authorization.",
    icon: CheckCircle2,
    color: "bg-rose-500/15 text-rose-400"
  },
  {
    type: "supplier_communication",
    name: "Supplier Communication Agent",
    role: "Supplier Relations Coordinator",
    description: "Drafts and sends purchase order emails, tracks supplier replies, detects delivery delays, and suggests alternatives.",
    icon: Mail,
    color: "bg-sky-500/15 text-sky-400"
  },
  {
    type: "customer_response",
    name: "Customer Response Agent",
    role: "Support & Dispatch Coordinator",
    description: "Generates custom confirmation or restocking status email notifications, select templates, and sends them to customers.",
    icon: Mail,
    color: "bg-indigo-500/15 text-indigo-400"
  }
];

export default function AIWorkforcePage() {
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [selectedAgentType, setSelectedAgentType] = useState<string>("customer_intelligence");
  const [agentHealthList, setAgentHealthList] = useState<any[]>([]);
  const [stats, setStats] = useState<AgentStats | null>(null);
  const [executions, setExecutions] = useState<AgentExecutionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Test panel state
  const [emailBody, setEmailBody] = useState(SAMPLE_EMAILS[0].body);
  const [senderName, setSenderName] = useState(SAMPLE_EMAILS[0].sender_name);
  const [senderEmail, setSenderEmail] = useState(SAMPLE_EMAILS[0].sender_email);
  const [subject, setSubject] = useState(SAMPLE_EMAILS[0].subject);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<AgentRunResponse | null>(null);
  const [runError, setRunError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      const [ag, health] = await Promise.all([
        agentService.listAgents(),
        workflowService.getAgentHealth(),
      ]);
      setAgents(ag);
      setAgentHealthList(health);

      // Load specific details for selected agent
      const [ex, st] = await Promise.all([
        agentService.getExecutions(1, 10, selectedAgentType),
        agentService.getStats(selectedAgentType),
      ]);
      setExecutions(ex.items);
      setStats(st);
      setError(null);
    } catch {
      // Backend offline — graceful degradation
    } finally {
      setLoading(false);
    }
  }, [selectedAgentType]);

  useEffect(() => { loadData(); }, [loadData]);

  const handleSampleSelect = (sample: typeof SAMPLE_EMAILS[0]) => {
    setEmailBody(sample.body);
    setSenderName(sample.sender_name);
    setSenderEmail(sample.sender_email);
    setSubject(sample.subject);
    setResult(null);
    setRunError(null);
  };

  const handleRun = async () => {
    if (!emailBody.trim()) return;
    setRunning(true);
    setResult(null);
    setRunError(null);
    try {
      const res = await agentService.runCustomerIntelligenceAgent({
        body: emailBody,
        sender_name: senderName,
        sender_email: senderEmail,
        subject: subject,
      });
      setResult(res);
      loadData();
    } catch (e: any) {
      setRunError(e?.message ?? "Failed to run agent. Is the backend running?");
    } finally {
      setRunning(false);
    }
  };

  const selectedCanonical = CANONICAL_AGENTS.find((a) => a.type === selectedAgentType)!;
  const agentInfo = agents.find((a) => a.agent_type === selectedAgentType) || {
    name: selectedCanonical.name,
    role: selectedCanonical.role,
    description: selectedCanonical.description,
    agent_type: selectedAgentType,
    version: "1.0.0",
    supported_intents: selectedAgentType === "customer_intelligence" ? [
      "Product Inquiry", "Bulk Purchase", "Stock Availability",
      "Order Status", "Refund Request", "Complaint",
      "Supplier Inquiry", "General Question"
    ] : [],
    next_agent: selectedCanonical.type === "customer_intelligence" ? "inventory" : undefined
  };

  const isBackendOffline = !loading && agents.length === 0;

  return (
    <>
      <PageHeader
        title="AI Workforce"
        description="Autonomous AI agents that independently analyse, decide, and act — no human intervention required."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "AI Workforce" }]}
        actions={
          <button
            onClick={loadData}
            className="flex items-center gap-2 px-3 h-9 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
          >
            <RefreshCw className={cn("w-3.5 h-3.5", loading && "animate-spin")} />
            Refresh
          </button>
        }
      />

      {isBackendOffline && (
        <div className="mb-6 p-4 rounded-xl border border-amber-500/30 bg-amber-500/10 text-amber-400 text-sm flex items-center gap-3">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>
            Backend is offline. Start it with <code className="bg-black/30 px-1.5 py-0.5 rounded text-xs">uvicorn app.main:app --reload --port 8000</code> to run live agents.
          </span>
        </div>
      )}

      {/* 7 Agents Workforce Status Grid */}
      <div className="mb-8">
        <h2 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-4 flex items-center gap-1.5">
          <Cpu className="w-3.5 h-3.5 text-indigo-400" />
          AI Workforce Registry ({CANONICAL_AGENTS.length} Active Agents)
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-3">
          {CANONICAL_AGENTS.map((canonical) => {
            const isSelected = selectedAgentType === canonical.type;
            const healthRecord = agentHealthList.find((h) => h.agent_type === canonical.type);

            // Compute health status
            let healthStatus = "Idle";
            let healthColor = "text-slate-400 bg-slate-500/10 border-slate-500/10";
            if (healthRecord && healthRecord.total_executions > 0) {
              const sr = healthRecord.success_rate;
              if (sr >= 0.95) {
                healthStatus = "Healthy";
                healthColor = "text-emerald-400 bg-emerald-400/10 border-emerald-400/20";
              } else if (sr >= 0.8) {
                healthStatus = "Warning";
                healthColor = "text-amber-400 bg-amber-400/10 border-amber-400/20";
              } else {
                healthStatus = "Degraded";
                healthColor = "text-rose-400 bg-rose-400/10 border-rose-400/20";
              }
            }

            const Icon = canonical.icon;

            return (
              <div
                key={canonical.type}
                onClick={() => setSelectedAgentType(canonical.type)}
                className={cn(
                  "p-4 rounded-xl border transition-all cursor-pointer flex flex-col justify-between min-h-[160px]",
                  isSelected
                    ? "bg-indigo-500/5 border-indigo-500/40 shadow-md shadow-indigo-500/5"
                    : "glass border-white/5 hover:border-white/10 hover:bg-white/2"
                )}
              >
                <div>
                  <div className="flex items-center justify-between gap-1.5 mb-2.5">
                    <div className={cn("p-1.5 rounded-lg", canonical.color)}>
                      <Icon className="w-4 h-4" />
                    </div>
                    <span className={cn("text-[9px] px-1.5 py-0.5 rounded border font-semibold uppercase tracking-wider whitespace-nowrap", healthColor)}>
                      {healthStatus}
                    </span>
                  </div>
                  <h3 className="font-semibold text-xs text-foreground leading-tight truncate">{canonical.name}</h3>
                  <p className="text-[10px] text-muted-foreground mt-0.5 truncate">{canonical.role}</p>
                </div>

                <div className="mt-4 pt-2 border-t border-white/5 text-[10px] text-muted-foreground space-y-1">
                  <div className="flex justify-between">
                    <span>Rate:</span>
                    <span className="text-foreground font-semibold">
                      {healthRecord ? `${(healthRecord.success_rate * 100).toFixed(0)}%` : "100%"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>Latency:</span>
                    <span className="text-foreground font-medium">
                      {healthRecord && healthRecord.avg_execution_time_ms ? `${Math.round(healthRecord.avg_execution_time_ms)}ms` : "—"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span>Tasks:</span>
                    <span className="text-foreground font-medium">
                      {healthRecord ? healthRecord.total_executions : 0}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
        {/* Left column — Agent card + stats + executions */}
        <div className="xl:col-span-2 space-y-5">

          {/* Agent Card */}
          <div className="glass rounded-xl border border-white/5 overflow-hidden">
            <div className="bg-gradient-to-br from-indigo-500/10 to-violet-500/10 px-5 pt-5 pb-4 border-b border-white/5">
              <div className="flex items-start gap-4">
                <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-indigo-500/30">
                  {(() => {
                    const Icon = selectedCanonical.icon;
                    return <Icon className="w-6 h-6 text-white" />;
                  })()}
                </div>
                <div>
                  <div className="flex items-center gap-2 mb-0.5">
                    <h2 className="font-semibold text-foreground">
                      {agentInfo?.name}
                    </h2>
                    <span className="flex items-center gap-1 text-xs px-2 py-0.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      Active
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {agentInfo?.role}
                  </p>
                  <p className="text-xs text-muted-foreground/60 mt-0.5">
                    v{agentInfo?.version ?? "1.0.0"}
                  </p>
                </div>
              </div>
            </div>
            <div className="px-5 py-4">
              <p className="text-sm text-muted-foreground leading-relaxed mb-4">
                {agentInfo?.description}
              </p>

              {/* Supported intents */}
              {agentInfo?.supported_intents && agentInfo.supported_intents.length > 0 && (
                <>
                  <p className="text-xs text-muted-foreground uppercase tracking-wider font-medium mb-2">
                    Supported Intents
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {agentInfo.supported_intents.map((intent) => (
                      <span key={intent} className={cn(
                        "text-xs px-2 py-0.5 rounded-full",
                        INTENT_COLORS[intent] ?? "text-slate-400 bg-slate-400/10"
                      )}>
                        {intent}
                      </span>
                    ))}
                  </div>
                </>
              )}

              {/* Next agent */}
              {agentInfo?.next_agent && (
                <div className="mt-4 flex items-center gap-2 text-xs text-muted-foreground">
                  <ChevronRight className="w-3.5 h-3.5" />
                  Routes to: <span className="text-violet-400">{agentInfo.next_agent}</span>
                </div>
              )}
            </div>
          </div>

          {/* Live Stats */}
          <div>
            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3 flex items-center gap-2">
              <BarChart3 className="w-3.5 h-3.5" />Live Stats
            </p>
            <div className="grid grid-cols-2 gap-2">
              <StatCard
                label="Total Runs"
                value={stats?.total_executions ?? 0}
                icon={Activity}
                accent="bg-indigo-500/15 text-indigo-400"
              />
              <StatCard
                label="Success Rate"
                value={stats ? `${(stats.success_rate * 100).toFixed(0)}%` : "0%"}
                sub={stats ? `${stats.successful_executions} succeeded` : undefined}
                icon={CheckCircle2}
                accent="bg-emerald-500/15 text-emerald-400"
              />
              <StatCard
                label="Avg Confidence"
                value={stats && stats.avg_confidence ? `${(stats.avg_confidence * 100).toFixed(0)}%` : "—"}
                icon={Star}
                accent="bg-violet-500/15 text-violet-400"
              />
              <StatCard
                label="Avg Response"
                value={stats ? `${Math.round(stats.avg_execution_time_ms)}ms` : "—"}
                icon={Clock}
                accent="bg-sky-500/15 text-sky-400"
              />
              <StatCard
                label="Tokens Used"
                value={stats?.total_tokens_used.toLocaleString() ?? 0}
                icon={Cpu}
                accent="bg-amber-500/15 text-amber-400"
              />
              <StatCard
                label="Today"
                value={stats?.executions_today ?? 0}
                sub="executions"
                icon={Zap}
                accent="bg-rose-500/15 text-rose-400"
              />
            </div>
          </div>

          {/* Recent Executions */}
          <div>
            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3 flex items-center gap-2">
              <History className="w-3.5 h-3.5" />Recent Executions
            </p>
            {loading ? (
              <div className="space-y-2">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className="skeleton h-16 rounded-lg" />
                ))}
              </div>
            ) : executions.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground text-sm glass rounded-xl border border-white/5">
                <History className="w-6 h-6 mx-auto mb-2 opacity-30" />
                No executions recorded yet.
              </div>
            ) : (
              <div className="space-y-2">
                {executions.map((exec) => (
                  <ExecutionRow key={exec.id} exec={exec} />
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right column — Live Test Panel */}
        <div className="xl:col-span-3 space-y-5">
          <div className="glass rounded-xl border border-white/5 overflow-hidden">
            <div className="px-5 py-4 border-b border-white/5 bg-white/2">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500/20 to-violet-500/20 flex items-center justify-center">
                  <Play className="w-4 h-4 text-indigo-400" />
                </div>
                <div>
                  <h3 className="font-medium text-foreground">Live Agent Test Panel</h3>
                  <p className="text-xs text-muted-foreground">
                    Simulate an incoming customer email and see the agent analyse it in real time.
                  </p>
                </div>
              </div>
            </div>

            <div className="p-5 space-y-4">
              {/* Sample email quick-load */}
              <div>
                <p className="text-xs text-muted-foreground mb-2">Quick load sample:</p>
                <div className="flex flex-wrap gap-2">
                  {SAMPLE_EMAILS.map((sample) => (
                    <button
                      key={sample.label}
                      onClick={() => handleSampleSelect(sample)}
                      className="text-xs px-3 py-1.5 rounded-lg border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
                    >
                      {sample.label}
                    </button>
                  ))}
                </div>
              </div>

              {/* Sender info */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-muted-foreground mb-1 block">Sender Name</label>
                  <input
                    value={senderName}
                    onChange={(e) => setSenderName(e.target.value)}
                    className="w-full h-9 px-3 rounded-lg text-sm bg-white/5 border border-white/10 text-foreground focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all"
                    placeholder="Customer name"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1 block">Email Address</label>
                  <input
                    value={senderEmail}
                    onChange={(e) => setSenderEmail(e.target.value)}
                    className="w-full h-9 px-3 rounded-lg text-sm bg-white/5 border border-white/10 text-foreground focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all"
                    placeholder="customer@company.com"
                  />
                </div>
              </div>

              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Subject</label>
                <input
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="w-full h-9 px-3 rounded-lg text-sm bg-white/5 border border-white/10 text-foreground focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all"
                  placeholder="Email subject"
                />
              </div>

              {/* Email body */}
              <div>
                <label className="text-xs text-muted-foreground mb-1 block">Email Body</label>
                <textarea
                  value={emailBody}
                  onChange={(e) => setEmailBody(e.target.value)}
                  rows={6}
                  className="w-full px-3 py-2.5 rounded-lg text-sm bg-white/5 border border-white/10 text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all resize-none"
                  placeholder="Paste customer email content here…"
                />
              </div>

              {/* Run button */}
              <button
                onClick={handleRun}
                disabled={running || !emailBody.trim()}
                className={cn(
                  "w-full h-10 rounded-lg text-sm font-medium flex items-center justify-center gap-2 transition-all",
                  "bg-gradient-to-r from-indigo-600 to-violet-600 text-white",
                  "hover:from-indigo-500 hover:to-violet-500 shadow-lg shadow-indigo-500/20",
                  "disabled:opacity-50 disabled:cursor-not-allowed disabled:shadow-none"
                )}
              >
                {running
                  ? <><Loader2 className="w-4 h-4 animate-spin" />Analysing email…</>
                  : <><Brain className="w-4 h-4" />Run Customer Intelligence Agent</>
                }
              </button>

              {/* Error */}
              {runError && (
                <div className="p-3 rounded-lg border border-rose-500/30 bg-rose-500/10 text-rose-400 text-sm">
                  {runError}
                </div>
              )}
            </div>
          </div>

          {/* Result */}
          {result && (
            <div className="glass rounded-xl border border-white/5 p-5">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-4 flex items-center gap-2">
                <Bot className="w-3.5 h-3.5" />Agent Output
              </p>
              <AnalysisResult result={result} />
            </div>
          )}

          {/* Architecture info — shown before first run */}
          {!result && (
            <div className="glass rounded-xl border border-white/5 p-5">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-4">
                Agent Framework Architecture
              </p>
              <div className="space-y-2">
                {[
                  { step: "1", label: "Email Received", desc: "Raw email body or DB record ID accepted", color: "bg-indigo-500" },
                  { step: "2", label: "Prompt Built", desc: "PromptManager injects email into system prompt template", color: "bg-violet-500" },
                  { step: "3", label: "LLM Called", desc: "Groq or OpenRouter adapter sends request with retry handler", color: "bg-sky-500" },
                  { step: "4", label: "JSON Parsed", desc: "Structured output extracted and validated via Pydantic", color: "bg-emerald-500" },
                  { step: "5", label: "Log Saved", desc: "ExecutionLogger records full run to AgentExecution table", color: "bg-amber-500" },
                  { step: "6", label: "Next Agent Triggered", desc: "Output routed to Inventory / Procurement / Support agent", color: "bg-rose-500" },
                ].map(({ step, label, desc, color }) => (
                  <div key={step} className="flex items-start gap-3">
                    <div className={cn("w-5 h-5 rounded-full text-white flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5", color)}>
                      {step}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">{label}</p>
                      <p className="text-xs text-muted-foreground">{desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
