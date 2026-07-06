"use client";

import { useEffect, useState } from "react";
import {
  Package, Building2, AlertTriangle, XCircle,
  RefreshCw, Brain, Zap, Activity, TrendingUp, CheckCircle,
  Clock, Mail, ArrowRight, Loader2, Inbox, MessageSquare
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { inventoryService } from "@/services/inventoryService";
import { dealerService } from "@/services/dealerService";
import { workflowService, type SupervisorDashboardStats } from "@/services/workflowService";
import { purchaseOrderService, type PendingPurchaseOrder } from "@/services/purchaseOrderService";
import { customerService, type CustomerEmailRecord } from "@/services/customerService";
import { api } from "@/lib/api";
import type { InventoryStats, DealerStats } from "@/types/inventory";
import { formatCurrency } from "@/utils/stockStatus";
import { cn } from "@/lib/utils";
import Link from "next/link";

function StatCard({
  label, value, sub, icon: Icon, accent, href, loading,
}: {
  label: string; value: string | number; sub?: string;
  icon: React.ElementType; accent: string; href?: string; loading?: boolean;
}) {
  const inner = (
    <div className={cn(
      "glass rounded-xl p-5 border border-white/5 transition-all",
      href && "hover:border-white/10 cursor-pointer"
    )}>
      <div className="flex items-start justify-between mb-3">
        <div className={cn("p-2.5 rounded-lg", accent)}>
          <Icon className="w-4 h-4" />
        </div>
        {href && <TrendingUp className="w-3.5 h-3.5 text-muted-foreground" />}
      </div>
      {loading ? (
        <div className="skeleton h-8 w-24 rounded mb-1" />
      ) : (
        <p className="text-3xl font-bold text-foreground tracking-tight">{value}</p>
      )}
      <p className="text-sm text-muted-foreground mt-1">{label}</p>
      {sub && !loading && <p className="text-xs text-muted-foreground/60 mt-0.5">{sub}</p>}
    </div>
  );

  return href ? <Link href={href}>{inner}</Link> : inner;
}

function AIAgentCard({
  name, description, status, icon: Icon, color,
}: { name: string; description: string; status: string; icon: React.ElementType; color: string }) {
  return (
    <div className="glass rounded-xl p-4 border border-white/5 flex items-start gap-4">
      <div className={cn("p-2.5 rounded-lg flex-shrink-0", color)}>
        <Icon className="w-4 h-4" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-medium text-sm text-foreground">{name}</h3>
          <span className="text-xs px-2 py-0.5 rounded-full border border-white/10 bg-white/5 text-muted-foreground whitespace-nowrap">
            {status}
          </span>
        </div>
        <p className="text-xs text-muted-foreground mt-1 leading-relaxed">{description}</p>
      </div>
    </div>
  );
}

const AI_AGENTS = [
  {
    name: "Inventory Agent",
    description: "Monitors stock levels and triggers automatic reorder recommendations when items fall below threshold.",
    status: "Ready",
    icon: Package,
    color: "bg-indigo-500/15 text-indigo-400",
  },
  {
    name: "Procurement Agent",
    description: "Evaluates purchase order opportunities, validates dealer pricing, and drafts PO submissions.",
    status: "Ready",
    icon: RefreshCw,
    color: "bg-violet-500/15 text-violet-400",
  },
  {
    name: "Analytics Agent",
    description: "Generates operational insights, demand forecasting, and supplier performance reports.",
    status: "Ready",
    icon: Activity,
    color: "bg-sky-500/15 text-sky-400",
  },
  {
    name: "Supervisor Agent",
    description: "Orchestrates all sub-agents, handles escalations, and manages human-in-the-loop approvals.",
    status: "Ready",
    icon: Brain,
    color: "bg-emerald-500/15 text-emerald-400",
  },
];

export default function DashboardPage() {
  const [inventoryStats, setInventoryStats] = useState<InventoryStats | null>(null);
  const [dealerStats, setDealerStats] = useState<DealerStats | null>(null);
  const [dashboardStats, setDashboardStats] = useState<SupervisorDashboardStats | null>(null);
  const [pendingApprovals, setPendingApprovals] = useState<PendingPurchaseOrder[]>([]);
  const [recentEmails, setRecentEmails] = useState<CustomerEmailRecord[]>([]);
  const [recentPOs, setRecentPOs] = useState<any[]>([]);
  const [recentReplies, setRecentReplies] = useState<any[]>([]);
  const [latestMonitorRun, setLatestMonitorRun] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      const [inv, deal, dbStats, pending, emails, pos, replies, monitorRuns] = await Promise.all([
        inventoryService.getStats(),
        dealerService.getStats(),
        workflowService.getDashboardStats(),
        purchaseOrderService.getPendingApprovals(),
        customerService.getInboxMessages(0, 5),
        purchaseOrderService.getPurchaseOrders(0, 5),
        api.get<any[]>("/supplier-communication/replies"),
        workflowService.getMonitorRuns(0, 1),
      ]);
      setInventoryStats(inv);
      setDealerStats(deal);
      setDashboardStats(dbStats);
      setPendingApprovals(pending);
      setRecentEmails(emails);
      setRecentPOs(pos);
      setRecentReplies(replies);
      if (monitorRuns && monitorRuns.length > 0) {
        setLatestMonitorRun(monitorRuns[0]);
      }
    } catch (e: any) {
      console.error(e);
      setError("Failed to load dashboard metrics. Is the backend API running?");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const agentsList = [
    { name: "Supervisor Agent", role: "Workforce Orchestrator", status: "Active", type: "supervisor" },
    { name: "Customer Intelligence Agent", role: "Email Analyst", status: "Active", type: "customer_intelligence" },
    { name: "Inventory Agent", role: "Stock Allocator", status: "Active", type: "inventory" },
    { name: "Procurement Agent", role: "Purchasing Assistant", status: "Active", type: "procurement" },
    { name: "Approval Agent", role: "Compliance Validator", status: "Active", type: "approval" },
    { name: "Supplier Communication Agent", role: "Supplier Relations", status: "Active", type: "supplier_communication" },
    { name: "Customer Response Agent", role: "Support Dispatcher", status: "Active", type: "customer_response" }
  ];

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Operations overview — live inventory health, agent status, and business metrics."
        breadcrumbs={[{ label: "Dashboard" }]}
        actions={
          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center gap-2 px-3 h-9 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
          >
            <RefreshCw className={cn("w-3.5 h-3.5", loading && "animate-spin")} />
            Refresh
          </button>
        }
      />

      {error && (
        <div className="mb-6 p-4 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-400 text-sm flex items-center gap-3">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 mb-6">
        <StatCard
          label="Running Workflows"
          value={dashboardStats?.workflows.running ?? 0}
          icon={RefreshCw}
          accent="bg-blue-500/15 text-blue-400"
          href="/workflows"
          loading={loading}
        />
        <StatCard
          label="Completed Today"
          value={dashboardStats?.workflows.completed_today ?? 0}
          icon={CheckCircle}
          accent="bg-emerald-500/15 text-emerald-400"
          href="/workflows"
          loading={loading}
        />
        <StatCard
          label="Failed Today"
          value={dashboardStats?.workflows.failed_today ?? 0}
          icon={XCircle}
          accent="bg-rose-500/15 text-rose-400"
          href="/workflows"
          loading={loading}
        />
        <StatCard
          label="Success Rate"
          value={dashboardStats ? `${(dashboardStats.workflows.completion_rate * 100).toFixed(0)}%` : "0%"}
          icon={TrendingUp}
          accent="bg-indigo-500/15 text-indigo-400"
          loading={loading}
        />
        <StatCard
          label="Avg Latency"
          value={dashboardStats ? `${Math.round(dashboardStats.performance.avg_execution_time_ms)}ms` : "0ms"}
          icon={Clock}
          accent="bg-sky-500/15 text-sky-400"
          loading={loading}
        />
        <StatCard
          label="Pending Approvals"
          value={pendingApprovals.length}
          icon={AlertTriangle}
          accent="bg-amber-500/15 text-amber-400"
          href="/procurement"
          loading={loading}
        />
      </div>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-6">
        {/* Left Column: AI Workforce Status & Timeline */}
        <div className="lg:col-span-6 space-y-6">
          {/* AI Workforce Panel */}
          <div className="glass border border-white/5 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-white/5 pb-3">
              <h2 className="font-semibold text-foreground text-sm flex items-center gap-2">
                <Brain className="w-4 h-4 text-indigo-400" />
                AI Workforce Status ({dashboardStats?.workforce.active_agents ?? 7} Active)
              </h2>
              <Link href="/ai-workforce" className="text-xs text-indigo-400 hover:underline">Manage Agents</Link>
            </div>
            <div className="space-y-2.5 max-h-[300px] overflow-y-auto pr-1">
              {agentsList.map((agent) => {
                const health = dashboardStats?.agent_health.find(h => h.agent_type === agent.type);
                const rate = health ? `${(health.success_rate * 100).toFixed(0)}%` : "100%";
                const runs = health ? health.total_executions : 0;
                return (
                  <div key={agent.name} className="flex items-center justify-between p-3 rounded-lg border border-white/5 bg-white/2 hover:border-white/10 transition-all">
                    <div className="flex items-center gap-3">
                      <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      <div>
                        <h4 className="text-xs font-semibold text-foreground leading-none">{agent.name}</h4>
                        <p className="text-[10px] text-muted-foreground mt-1">{agent.role}</p>
                      </div>
                    </div>
                    <div className="text-right text-[10px] text-muted-foreground flex gap-4">
                      <span>Rate: <span className="text-foreground font-semibold">{rate}</span></span>
                      <span>Tasks: <span className="text-foreground font-medium">{runs}</span></span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Workflow Monitor visual execution chain */}
          <div className="glass border border-white/5 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-white/5 pb-3">
              <h2 className="font-semibold text-foreground text-sm flex items-center gap-2">
                <Activity className="w-4 h-4 text-violet-400" />
                Workflow Monitor Timeline
              </h2>
              <Link href="/workflows" className="text-xs text-violet-400 hover:underline">View History</Link>
            </div>
            
            {loading ? (
              <div className="py-12 flex flex-col items-center justify-center text-muted-foreground">
                <Loader2 className="w-6 h-6 animate-spin text-indigo-400 mb-2" />
                <span className="text-xs">Loading live monitor...</span>
              </div>
            ) : latestMonitorRun ? (
              <div className="space-y-4 animate-in fade-in duration-200">
                <div className="flex justify-between items-center text-xs">
                  <div>
                    <p className="font-medium text-foreground">{latestMonitorRun.workflow_name}</p>
                    <p className="text-[10px] text-muted-foreground mt-0.5">Run #{latestMonitorRun.workflow_id} · Triggered {new Date(latestMonitorRun.started_at).toLocaleTimeString()}</p>
                  </div>
                  <span className={cn(
                    "text-[10px] px-2 py-0.5 rounded-full border uppercase tracking-wider font-semibold",
                    latestMonitorRun.current_state === "completed" && "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
                    latestMonitorRun.current_state === "failed" && "text-rose-400 bg-rose-500/10 border-rose-500/20",
                    latestMonitorRun.current_state === "running" && "text-blue-400 bg-blue-500/10 border-blue-500/20"
                  )}>
                    {latestMonitorRun.current_state}
                  </span>
                </div>

                <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 text-center text-[10px] bg-black/20 p-4 rounded-xl border border-white/5">
                  {latestMonitorRun.execution_chain.map((step: any) => (
                    <div key={step.agent_type} className="space-y-1">
                      <div className={cn(
                        "mx-auto w-6 h-6 rounded-full flex items-center justify-center border font-bold text-[9px] transition-all",
                        step.status === "completed" && "bg-emerald-500/25 border-emerald-500 text-emerald-400",
                        step.status === "running" && "bg-blue-500/25 border-blue-500 text-blue-400 animate-pulse",
                        step.status === "failed" && "bg-rose-500/25 border-rose-500 text-rose-400",
                        step.status === "skipped" && "bg-slate-500/25 border-slate-500 text-slate-400",
                        step.status === "pending" && "bg-slate-800 border-slate-700 text-slate-500"
                      )}>
                        {step.step}
                      </div>
                      <div className="truncate font-semibold text-foreground/80">{step.agent_name.replace(" Agent", "")}</div>
                      <div className="text-[8px] text-muted-foreground/60 font-mono truncate">{step.execution_time_ms ? `${step.execution_time_ms}ms` : step.status}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-center py-10 text-muted-foreground text-xs border border-white/5 rounded-xl bg-black/10">
                <Inbox className="w-8 h-8 mx-auto mb-2 opacity-30 text-indigo-400" />
                No workflow run data available.
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Pending Approvals & Recent Customer Emails */}
        <div className="lg:col-span-6 space-y-6">
          {/* Pending Approvals */}
          <div className="glass border border-white/5 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-white/5 pb-3">
              <h2 className="font-semibold text-foreground text-sm flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                Pending Approvals ({pendingApprovals.length})
              </h2>
              <Link href="/procurement" className="text-xs text-amber-400 hover:underline">Approvals Queue</Link>
            </div>
            
            {loading ? (
              <div className="space-y-2">
                {Array.from({ length: 2 }).map((_, i) => (
                  <div key={i} className="skeleton h-14 rounded-lg" />
                ))}
              </div>
            ) : pendingApprovals.length === 0 ? (
              <div className="text-center py-10 text-muted-foreground text-xs border border-white/5 rounded-xl bg-black/10">
                <CheckCircle className="w-8 h-8 mx-auto mb-2 opacity-30 text-emerald-400" />
                No pending approvals. All purchase orders are resolved.
              </div>
            ) : (
              <div className="space-y-2.5 max-h-[160px] overflow-y-auto pr-1">
                {pendingApprovals.map((po) => (
                  <div key={po.id} className="flex justify-between items-center p-3 rounded-lg border border-white/5 bg-white/2 hover:border-white/10 transition-all text-xs">
                    <div>
                      <p className="font-semibold text-foreground font-mono">{po.po_number}</p>
                      <p className="text-[10px] text-muted-foreground mt-0.5">Supplier: {po.supplier_name}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-foreground">{formatCurrency(po.total_amount)}</p>
                      <Link href="/procurement" className="text-[10px] text-indigo-400 hover:underline font-medium block mt-0.5">Authorize PO</Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent Customer Emails */}
          <div className="glass border border-white/5 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-white/5 pb-3">
              <h2 className="font-semibold text-foreground text-sm flex items-center gap-2">
                <Mail className="w-4 h-4 text-sky-400" />
                Recent Customer Emails
              </h2>
              <Link href="/workflows" className="text-xs text-sky-400 hover:underline">Simulate Intake</Link>
            </div>

            {loading ? (
              <div className="space-y-2">
                {Array.from({ length: 2 }).map((_, i) => (
                  <div key={i} className="skeleton h-14 rounded-lg" />
                ))}
              </div>
            ) : recentEmails.length === 0 ? (
              <div className="text-center py-10 text-muted-foreground text-xs border border-white/5 rounded-xl bg-black/10">
                <Inbox className="w-8 h-8 mx-auto mb-2 opacity-30 text-sky-400" />
                No emails received yet.
              </div>
            ) : (
              <div className="space-y-2.5 max-h-[160px] overflow-y-auto pr-1">
                {recentEmails.map((email) => (
                  <div key={email.id} className="flex justify-between items-center p-3 rounded-lg border border-white/5 bg-white/2 hover:border-white/10 transition-all text-xs">
                    <div className="min-w-0 flex-1 pr-4">
                      <p className="font-semibold text-foreground truncate">{email.subject || "No Subject"}</p>
                      <p className="text-[10px] text-muted-foreground truncate mt-0.5">From: {email.sender}</p>
                    </div>
                    <div className="text-right flex-shrink-0">
                      <span className={cn(
                        "text-[9px] px-1.5 py-0.5 rounded border uppercase tracking-wider font-semibold",
                        email.status === "processed" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" : "text-blue-400 bg-blue-500/10 border-blue-500/20"
                      )}>
                        {email.status}
                      </span>
                      <p className="text-[9px] text-muted-foreground mt-1">{new Date(email.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Supplier Replies & Recent Purchase Orders */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Recent Supplier activity replies */}
        <div className="lg:col-span-7 glass border border-white/5 rounded-xl p-5 space-y-4">
          <h2 className="font-semibold text-foreground text-sm flex items-center gap-2 border-b border-white/5 pb-3">
            <MessageSquare className="w-4 h-4 text-violet-400" />
            Recent Supplier Activity & Inbound Replies
          </h2>
          
          {loading ? (
            <div className="p-8 text-center text-xs text-muted-foreground">Loading supplier replies...</div>
          ) : recentReplies.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground text-xs bg-black/10 rounded-xl border border-white/5">
              No replies received from suppliers yet.
            </div>
          ) : (
            <div className="overflow-x-auto text-xs">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-white/5 text-[10px] text-muted-foreground uppercase bg-white/1 font-semibold">
                    <th className="py-2.5 px-3">PO Number</th>
                    <th className="py-2.5 px-3">Subject</th>
                    <th className="py-2.5 px-3">Delivery Status</th>
                    <th className="py-2.5 px-3">Received</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {recentReplies.slice(0, 5).map((reply) => (
                    <tr key={reply.id} className="hover:bg-white/2">
                      <td className="py-3 px-3 font-semibold text-foreground font-mono">{reply.po_number || "—"}</td>
                      <td className="py-3 px-3 text-muted-foreground max-w-[200px] truncate">{reply.email_subject || "Order Confirmation"}</td>
                      <td className="py-3 px-3">
                        <span className={cn(
                          "px-2 py-0.5 rounded text-[9px] font-bold border uppercase",
                          reply.delivery_status === "confirmed" && "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
                          reply.delivery_status === "delayed" && "text-rose-400 bg-rose-500/10 border-rose-500/20",
                          !reply.delivery_status && "text-slate-400 bg-slate-500/10 border-slate-500/20"
                        )}>
                          {reply.delivery_status || "received"}
                        </span>
                      </td>
                      <td className="py-3 px-3 text-muted-foreground font-mono text-[10px]">{new Date(reply.received_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Recent Purchase orders */}
        <div className="lg:col-span-5 glass border border-white/5 rounded-xl p-5 space-y-4">
          <h2 className="font-semibold text-foreground text-sm flex items-center gap-2 border-b border-white/5 pb-3">
            <Package className="w-4 h-4 text-emerald-400" />
            Recent Purchase Orders
          </h2>
          
          {loading ? (
            <div className="p-8 text-center text-xs text-muted-foreground">Loading purchase orders...</div>
          ) : recentPOs.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground text-xs bg-black/10 rounded-xl border border-white/5">
              No purchase orders created yet.
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[220px] overflow-y-auto pr-1">
              {recentPOs.slice(0, 4).map((po) => (
                <div key={po.id} className="flex justify-between items-center p-3 rounded-lg border border-white/5 bg-white/2 hover:border-white/10 transition-all text-xs">
                  <div>
                    <p className="font-semibold text-foreground font-mono">{po.po_number}</p>
                    <p className="text-[10px] text-muted-foreground mt-0.5">Dealer ID: #{po.supplier_id}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-foreground">{formatCurrency(po.total_amount)}</p>
                    <span className={cn(
                      "text-[9px] px-1.5 py-0.2 rounded border font-semibold uppercase tracking-wider",
                      po.status === "approved" || po.status === "sent" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" :
                      po.status === "rejected" ? "text-rose-400 bg-rose-500/10 border-rose-500/20" :
                      "text-amber-400 bg-amber-500/10 border-amber-500/20"
                    )}>
                      {po.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
