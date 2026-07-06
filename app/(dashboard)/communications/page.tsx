"use client";

import { useCallback, useEffect, useState } from "react";
import { 
  RefreshCw, Mail, CheckCircle2, AlertTriangle, Clock, 
  Send, Server, ShieldCheck, ChevronRight, Inbox, Eye, 
  Sparkles, Filter, Search, BarChart3
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { 
  communicationsService, 
  type CustomerResponseRecord, 
  type CommunicationsStats, 
  type EmailHistoryRecord 
} from "@/services/communicationsService";
import { cn } from "@/lib/utils";

export default function CustomerCommunicationsPage() {
  const [responses, setResponses] = useState<CustomerResponseRecord[]>([]);
  const [stats, setStats] = useState<CommunicationsStats | null>(null);
  const [selectedResponse, setSelectedResponse] = useState<CustomerResponseRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  // Filters
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [situationFilter, setSituationFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [resList, statsData] = await Promise.all([
        communicationsService.getCustomerResponses({
          situation: situationFilter || undefined,
          status: statusFilter || undefined,
        }),
        communicationsService.getStats()
      ]);
      
      setResponses(resList);
      setStats(statsData);
      
      // Auto-select first response if none selected
      if (resList.length > 0) {
        // If current selected is still in the list, keep it
        const currentSelectedId = selectedResponse?.id;
        const exists = resList.find(r => r.id === currentSelectedId);
        if (exists) {
          setSelectedResponse(exists);
        } else {
          setSelectedResponse(resList[0]);
        }
      } else {
        setSelectedResponse(null);
      }
    } catch (e: any) {
      console.error(e);
      setError(e?.message ?? "Failed to fetch communications history. Is the backend running?");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [situationFilter, statusFilter, selectedResponse?.id]);

  useEffect(() => {
    loadData();
  }, [situationFilter, statusFilter]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadData();
  };

  // Filter list by search query client-side too for responsive UX
  const filteredResponses = responses.filter(res => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      res.customer_email.toLowerCase().includes(q) ||
      (res.customer_name && res.customer_name.toLowerCase().includes(q)) ||
      (res.product && res.product.toLowerCase().includes(q)) ||
      res.situation.toLowerCase().includes(q) ||
      res.subject.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex justify-between items-center">
        <PageHeader 
          title="Customer Communications" 
          description="Monitor automated AI-generated customer notifications and email delivery audits."
        />
        <button
          onClick={handleRefresh}
          disabled={loading || refreshing}
          className={cn(
            "flex items-center gap-2 px-3 py-1.5 rounded-lg border",
            "bg-[hsl(var(--bg-elevated))] border-[hsl(var(--border-subtle))] hover:bg-[hsl(var(--bg-hover))]",
            "text-xs font-semibold text-[hsl(var(--text-secondary))] transition-all",
            "disabled:opacity-50"
          )}
        >
          <RefreshCw className={cn("w-3.5 h-3.5", refreshing && "animate-spin")} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-sm font-medium">
          {error}
        </div>
      )}

      {/* Stats Bar */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="glass-panel p-4 rounded-xl flex flex-col justify-between">
            <span className="text-[11px] text-[hsl(var(--text-muted))] uppercase font-semibold tracking-wider">
              Total Notifications
            </span>
            <div className="flex items-baseline gap-2 mt-2">
              <span className="text-2xl font-bold text-foreground">{stats.total_responses}</span>
              <span className="text-xs text-indigo-400 font-medium">AI generated</span>
            </div>
          </div>

          <div className="glass-panel p-4 rounded-xl flex flex-col justify-between">
            <span className="text-[11px] text-[hsl(var(--text-muted))] uppercase font-semibold tracking-wider">
              Sent & Delivered
            </span>
            <div className="flex items-baseline gap-2 mt-2">
              <span className="text-2xl font-bold text-emerald-400">{stats.sent_count}</span>
              <span className="text-xs text-emerald-400/70 font-medium">
                {stats.total_responses ? Math.round((stats.sent_count / stats.total_responses) * 100) : 0}%
              </span>
            </div>
          </div>

          <div className="glass-panel p-4 rounded-xl flex flex-col justify-between">
            <span className="text-[11px] text-[hsl(var(--text-muted))] uppercase font-semibold tracking-wider">
              Failed Attempts
            </span>
            <div className="flex items-baseline gap-2 mt-2">
              <span className={cn("text-2xl font-bold", stats.failed_count > 0 ? "text-rose-400" : "text-muted-foreground/40")}>
                {stats.failed_count}
              </span>
              {stats.failed_count > 0 && <span className="text-xs text-rose-400/80 font-medium">Needs Attention</span>}
            </div>
          </div>

          <div className="glass-panel p-4 rounded-xl flex flex-col justify-between">
            <span className="text-[11px] text-[hsl(var(--text-muted))] uppercase font-semibold tracking-wider">
              Avg latency
            </span>
            <div className="flex items-baseline gap-2 mt-2">
              <span className="text-2xl font-bold text-amber-400">
                {stats.avg_response_time_ms.toFixed(0)}<span className="text-xs font-normal">ms</span>
              </span>
              <span className="text-xs text-amber-400/70 font-medium">Local dispatch</span>
            </div>
          </div>

          <div className="glass-panel p-4 rounded-xl flex flex-col justify-between col-span-2 md:col-span-1">
            <span className="text-[11px] text-[hsl(var(--text-muted))] uppercase font-semibold tracking-wider">
              Providers
            </span>
            <div className="flex flex-wrap gap-1.5 mt-2">
              {Object.entries(stats.by_provider).map(([provider, count]) => (
                <span key={provider} className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-[9px] uppercase font-bold text-[hsl(var(--text-secondary))]">
                  {provider}: {count}
                </span>
              ))}
              {Object.keys(stats.by_provider).length === 0 && (
                <span className="text-xs text-[hsl(var(--text-muted))]">None active</span>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Main Content Pane */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        
        {/* Left Column: Response list with filters */}
        <div className="lg:col-span-5 space-y-4">
          
          {/* Filters card */}
          <div className="glass-panel p-4 rounded-xl space-y-3">
            <div className="flex items-center justify-between text-xs font-semibold text-[hsl(var(--text-secondary))] uppercase border-b border-white/5 pb-2">
              <span className="flex items-center gap-1.5"><Filter className="w-3.5 h-3.5" /> Filters</span>
              {(statusFilter || situationFilter || searchQuery) && (
                <button 
                  onClick={() => { setStatusFilter(""); setSituationFilter(""); setSearchQuery(""); }} 
                  className="text-violet-400 hover:text-violet-300 capitalize font-medium text-[10px]"
                >
                  Clear all
                </button>
              )}
            </div>

            {/* Search */}
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search recipient, product, email..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-black/35 border border-white/10 text-xs text-foreground focus:outline-none focus:border-violet-500/50"
              />
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[10px] text-muted-foreground mb-1 font-medium">Status</label>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="w-full px-2 py-1 rounded bg-black/40 border border-white/10 text-xs text-foreground focus:outline-none"
                >
                  <option value="">All Statuses</option>
                  <option value="sent">Sent</option>
                  <option value="failed">Failed</option>
                  <option value="pending">Pending</option>
                </select>
              </div>

              <div>
                <label className="block text-[10px] text-muted-foreground mb-1 font-medium">Situation</label>
                <select
                  value={situationFilter}
                  onChange={(e) => setSituationFilter(e.target.value)}
                  className="w-full px-2 py-1 rounded bg-black/40 border border-white/10 text-xs text-foreground focus:outline-none"
                >
                  <option value="">All Situations</option>
                  <option value="reservation_confirmed">Reservation Confirmed</option>
                  <option value="low_stock">Low Stock</option>
                  <option value="out_of_stock">Out of Stock</option>
                  <option value="restocking">Restocking</option>
                  <option value="purchase_confirmed">Order Confirmed</option>
                  <option value="supplier_delay">Supplier Delay</option>
                  <option value="delivery_confirmed">Delivery Confirmed</option>
                  <option value="refund_confirmation">Refund Initiated</option>
                  <option value="order_update">Order Update</option>
                  <option value="complaint_received">Complaint Received</option>
                </select>
              </div>
            </div>
          </div>

          {/* List Card */}
          <div className="glass-panel rounded-xl overflow-hidden">
            <div className="px-4 py-3 border-b border-white/5 bg-white/[0.01] flex justify-between items-center">
              <h3 className="text-xs font-semibold text-foreground uppercase tracking-wider">
                Recent Responses
              </h3>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-white/5 text-muted-foreground font-medium">
                {filteredResponses.length} showing
              </span>
            </div>

            <div className="divide-y divide-white/5 max-h-[500px] overflow-y-auto">
              {loading ? (
                <div className="p-8 text-center text-xs text-[hsl(var(--text-muted))] flex items-center justify-center gap-2">
                  <RefreshCw className="w-4 h-4 animate-spin text-violet-400" />
                  Loading responses...
                </div>
              ) : filteredResponses.length === 0 ? (
                <div className="p-12 text-center text-xs text-[hsl(var(--text-muted))] flex flex-col items-center gap-2">
                  <Inbox className="w-8 h-8 text-muted-foreground/30" />
                  No communications matching filters.
                </div>
              ) : (
                filteredResponses.map((res) => {
                  const isSelected = selectedResponse?.id === res.id;
                  return (
                    <button
                      key={res.id}
                      onClick={() => setSelectedResponse(res)}
                      className={cn(
                        "w-full p-4 flex flex-col gap-1.5 text-left transition-all",
                        isSelected 
                          ? "bg-violet-500/[0.08] hover:bg-violet-500/[0.1] border-l-2 border-violet-500" 
                          : "hover:bg-white/[0.02]"
                      )}
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-foreground truncate max-w-[150px]">
                          {res.customer_name || res.customer_email}
                        </span>
                        <span className="text-[9px] text-[hsl(var(--text-muted))]">
                          {new Date(res.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                      
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-[hsl(var(--text-secondary))] font-medium truncate max-w-[200px]">
                          {res.subject}
                        </span>
                        <span className={cn(
                          "px-1.5 py-0.2 rounded uppercase text-[8px] font-bold border",
                          res.status === "sent" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" :
                          res.status === "failed" ? "text-rose-400 bg-rose-500/10 border-rose-500/20" :
                          "text-amber-400 bg-amber-500/10 border-amber-500/20"
                        )}>
                          {res.status}
                        </span>
                      </div>

                      <div className="flex items-center gap-2 mt-1">
                        <span className="px-2 py-0.5 rounded bg-violet-500/10 border border-violet-500/20 text-[9px] font-medium text-violet-300 capitalize">
                          {res.situation.replace(/_/g, " ")}
                        </span>
                        {res.product && (
                          <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-[9px] text-muted-foreground truncate max-w-[140px]">
                            {res.product} {res.quantity ? `(x${res.quantity})` : ""}
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Response details & raw email audit */}
        <div className="lg:col-span-7">
          {selectedResponse ? (
            <div className="glass-panel rounded-xl overflow-hidden space-y-6 p-6">
              
              {/* Header Details */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-white/5 pb-4">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h2 className="text-base font-bold text-foreground">
                      Response #{selectedResponse.id}
                    </h2>
                    <span className="px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-[10px] font-semibold text-indigo-300 capitalize">
                      {selectedResponse.situation.replace(/_/g, " ")}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    Generated on {new Date(selectedResponse.created_at).toLocaleString()}
                  </p>
                </div>

                <div className="flex items-center gap-2 self-start sm:self-center">
                  <span className={cn(
                    "px-2.5 py-1 rounded-full text-xs font-semibold uppercase border tracking-wider",
                    selectedResponse.status === "sent" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" :
                    selectedResponse.status === "failed" ? "text-rose-400 bg-rose-500/10 border-rose-500/20" :
                    "text-amber-400 bg-amber-500/10 border-amber-500/20"
                  )}>
                    {selectedResponse.status}
                  </span>
                </div>
              </div>

              {/* Recipient card details */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 border border-white/5 p-4 rounded-xl bg-black/25">
                <div>
                  <p className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">Recipient Name</p>
                  <p className="font-semibold text-foreground text-xs mt-0.5">{selectedResponse.customer_name || "N/A"}</p>
                </div>
                <div>
                  <p className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">Recipient Email</p>
                  <p className="font-semibold text-foreground text-xs mt-0.5 truncate">{selectedResponse.customer_email}</p>
                </div>
                {selectedResponse.product && (
                  <div>
                    <p className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">Linked Item</p>
                    <p className="font-semibold text-foreground text-xs mt-0.5 truncate">
                      {selectedResponse.product} {selectedResponse.quantity ? `(x${selectedResponse.quantity})` : ""}
                    </p>
                  </div>
                )}
              </div>

              {/* Email Content Box */}
              <div className="space-y-2">
                <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                  <Send className="w-3.5 h-3.5 text-violet-400" /> Outgoing Message
                </span>
                <div className="border border-white/5 rounded-xl bg-black/40 overflow-hidden shadow-inner">
                  <div className="px-4 py-3 bg-white/[0.01] border-b border-white/5 text-xs text-[hsl(var(--text-secondary))] font-medium">
                    Subject: <span className="text-foreground font-semibold">{selectedResponse.subject}</span>
                  </div>
                  <div className="p-4 text-xs font-mono leading-relaxed text-muted-foreground whitespace-pre-wrap bg-black/10 select-all max-h-[300px] overflow-y-auto">
                    {selectedResponse.body}
                  </div>
                </div>
              </div>

              {/* Delivery / Audit Trace logs */}
              {selectedResponse.email_history && selectedResponse.email_history.length > 0 && (
                <div className="space-y-3 pt-2">
                  <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                    <Server className="w-3.5 h-3.5 text-emerald-400" /> Dispatch History & Audits
                  </span>
                  
                  <div className="divide-y divide-white/5 border border-white/5 rounded-xl bg-black/20">
                    {selectedResponse.email_history.map((hist) => (
                      <div key={hist.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-foreground">Provider: {hist.provider.toUpperCase()}</span>
                            <span className={cn(
                              "px-1.5 py-0.2 rounded text-[8px] uppercase font-bold border",
                              hist.delivery_status === "delivered" || hist.delivery_status === "simulated" 
                                ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" 
                                : "text-rose-400 bg-rose-500/10 border-rose-500/20"
                            )}>
                              {hist.delivery_status}
                            </span>
                          </div>
                          <p className="text-[10px] text-muted-foreground">
                            Attempted on {new Date(hist.created_at).toLocaleString()}
                          </p>
                          {hist.error_message && (
                            <p className="text-[10px] text-rose-400 font-medium bg-rose-500/5 p-1 px-2 rounded border border-rose-500/10 mt-1">
                              Error: {hist.error_message}
                            </p>
                          )}
                        </div>

                        <div className="text-right text-[11px] text-muted-foreground shrink-0">
                          <p>From: {hist.from_address}</p>
                          <p className="mt-0.5">Latency: <span className="text-foreground font-semibold">{hist.response_time_ms ?? 0}ms</span></p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Link back to Workflow Monitor */}
              {selectedResponse.workflow_log_id && (
                <div className="pt-2">
                  <a 
                    href={`/workflows?runId=${selectedResponse.workflow_log_id}`}
                    className="inline-flex items-center gap-1.5 text-xs text-violet-400 hover:text-violet-300 font-semibold transition-all hover:underline"
                  >
                    View agent trace execution in Workflow Monitor
                    <ChevronRight className="w-3.5 h-3.5" />
                  </a>
                </div>
              )}

            </div>
          ) : (
            <div className="glass-panel rounded-xl p-12 text-center text-xs text-[hsl(var(--text-muted))] flex flex-col items-center justify-center gap-3">
              <Mail className="w-10 h-10 text-muted-foreground/20 animate-pulse" />
              Select a customer response to view details and delivery audits.
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
