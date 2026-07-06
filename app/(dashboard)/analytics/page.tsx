"use client";

import { useEffect, useState } from "react";
import {
  BarChart3,
  Brain,
  Zap,
  Activity,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  TrendingUp,
  Clock,
  Coins,
  ShieldCheck,
  Truck,
  TrendingDown,
  Info,
  Layers,
  ArrowUpRight,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { analyticsService, type AnalyticsDashboardData } from "@/services/analyticsService";
import { cn } from "@/lib/utils";

function KpiCard({
  title,
  value,
  sub,
  icon: Icon,
  accent,
  loading,
}: {
  title: string;
  value: string | number;
  sub?: string;
  icon: React.ElementType;
  accent: string;
  loading?: boolean;
}) {
  return (
    <div className="glass rounded-xl p-5 border border-white/5 transition-all hover:border-white/10 shadow-[var(--shadow-sm)] flex flex-col justify-between h-full">
      <div>
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{title}</span>
          <div className={cn("p-2 rounded-lg", accent)}>
            <Icon className="w-4 h-4" />
          </div>
        </div>
        {loading ? (
          <div className="h-9 w-24 bg-white/10 animate-pulse rounded mb-2" />
        ) : (
          <p className="text-3xl font-extrabold text-foreground tracking-tight">{value}</p>
        )}
      </div>
      {sub && !loading && (
        <p className="text-xs text-muted-foreground/80 mt-2 flex items-center gap-1">
          <Info className="w-3.5 h-3.5 text-muted-foreground/40 flex-shrink-0" />
          <span>{sub}</span>
        </p>
      )}
    </div>
  );
}

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsDashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchAnalytics = async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);

    try {
      const res = await analyticsService.getDashboardData();
      setData(res);
    } catch (err: any) {
      console.error(err);
      setError(err?.message || "Failed to load operations analytics insights.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const healthScore = data?.operational_health_score ?? 0;
  const getHealthStatus = (score: number) => {
    if (score >= 90) return { label: "Optimal", color: "text-emerald-400 border-emerald-500/20 bg-emerald-500/10 shadow-emerald-500/5" };
    if (score >= 70) return { label: "Good", color: "text-sky-400 border-sky-500/20 bg-sky-500/10 shadow-sky-500/5" };
    if (score >= 50) return { label: "Warning", color: "text-amber-400 border-amber-500/20 bg-amber-500/10 shadow-amber-500/5" };
    return { label: "Critical", color: "text-rose-400 border-rose-500/20 bg-rose-500/10 shadow-rose-500/5" };
  };
  const healthStatus = getHealthStatus(healthScore);

  return (
    <>
      <PageHeader
        title="Executive Analytics"
        description="Daily operational intelligence, automated workflow KPIs, supplier reliability index, and AI optimization recommendations."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Analytics" }]}
        actions={
          <button
            onClick={() => fetchAnalytics(true)}
            disabled={loading || refreshing}
            className={cn(
              "btn btn-secondary flex items-center gap-2",
              refreshing && "opacity-75"
            )}
          >
            <RefreshCw className={cn("w-4 h-4", refreshing && "animate-spin")} />
            <span>{refreshing ? "Refreshing..." : "Refresh Insights"}</span>
          </button>
        }
      />

      {error && (
        <div className="glass rounded-xl p-5 border border-rose-500/20 bg-rose-500/10 flex items-start gap-3 mb-6">
          <AlertCircle className="w-5 h-5 text-rose-400 mt-0.5 flex-shrink-0" />
          <div className="flex-1">
            <h3 className="font-semibold text-sm text-foreground">Operational Insights Offline</h3>
            <p className="text-xs text-muted-foreground mt-1 leading-relaxed">{error}</p>
          </div>
        </div>
      )}

      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 gap-4">
          <RefreshCw className="w-8 h-8 text-[hsl(var(--color-primary))] animate-spin" />
          <p className="text-sm text-muted-foreground">Compiling operations history and executing strategic insights agent...</p>
        </div>
      ) : data ? (
        <div className="space-y-6">
          {/* Top Row: Health Score & KPIs */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Health Score Circular Gauge card */}
            <div className="lg:col-span-4 glass rounded-xl p-6 border border-white/5 flex flex-col justify-between relative overflow-hidden shadow-[var(--shadow-md)]">
              <div className="absolute top-0 right-0 p-8 opacity-[0.03] pointer-events-none">
                <Activity className="w-48 h-48 text-foreground" />
              </div>
              <div className="z-10">
                <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-4">Operational Health Index</h3>
                <div className="flex flex-col items-center justify-center my-4 relative">
                  <div className="w-36 h-36 rounded-full border-4 border-white/5 flex items-center justify-center relative shadow-[inset_0_0_20px_rgba(255,255,255,0.02)]">
                    {/* Glowing radial background depending on score */}
                    <div className={cn(
                      "absolute inset-2 rounded-full opacity-10 filter blur-xl",
                      healthScore >= 90 ? "bg-emerald-500" : healthScore >= 70 ? "bg-sky-500" : "bg-amber-500"
                    )} />
                    <div className="text-center z-10">
                      <p className="text-4xl font-extrabold text-foreground tracking-tight">{healthScore}%</p>
                      <p className="text-[10px] text-muted-foreground/60 mt-0.5">Weighted Score</p>
                    </div>
                  </div>
                  <span className={cn("mt-4 text-xs px-3 py-1 rounded-full border font-bold uppercase tracking-wider", healthStatus.color)}>
                    {healthStatus.label}
                  </span>
                </div>
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed mt-4 border-t border-white/5 pt-4 text-center z-10">
                Determined by overall order completion rate, low stock thresholds, and delayed supplier deliverables.
              </p>
            </div>

            {/* Workflow KPIs Grid */}
            <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 gap-6">
              <KpiCard
                title="Fulfillment Rate"
                value={`${(data.kpis.completion_rate * 100).toFixed(1)}%`}
                sub={`${data.kpis.completed_workflows} completed / ${data.kpis.total_workflows} total runs`}
                icon={CheckCircle2}
                accent="bg-emerald-500/10 text-emerald-400"
              />
              <KpiCard
                title="Avg Response Time"
                value={data.kpis.avg_completion_time_ms ? `${(data.kpis.avg_completion_time_ms / 1000).toFixed(2)}s` : "0.00s"}
                sub="Average end-to-end workflow execution latency"
                icon={Clock}
                accent="bg-sky-500/10 text-sky-400"
              />
              <KpiCard
                title="Agent Accuracy"
                value={`${(data.kpis.success_rate * 100).toFixed(1)}%`}
                sub={`${data.kpis.total_executions} sub-agent decision tasks`}
                icon={ShieldCheck}
                accent="bg-indigo-500/10 text-indigo-400"
              />
              <KpiCard
                title="Token Throughput"
                value={data.kpis.total_tokens_used.toLocaleString()}
                sub="Total compute tokens consumed in agent loops"
                icon={Coins}
                accent="bg-amber-500/10 text-amber-400"
              />
            </div>
          </div>

          {/* Middle Row: AI Summary & Recommendations */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* AI Executive Summary Card */}
            <div className="lg:col-span-7 glass rounded-xl p-6 border border-white/5 shadow-[var(--shadow-md)] flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 bg-purple-500/15 text-purple-400 rounded-lg">
                    <Brain className="w-5 h-5" />
                  </div>
                  <h3 className="font-semibold text-lg text-foreground">AI Executive Summary</h3>
                </div>
                <div className="text-muted-foreground text-sm leading-relaxed space-y-4 pr-2 max-h-[300px] overflow-y-auto">
                  {data.executive_summary.split("\n\n").map((para, idx) => (
                    <p key={idx}>{para}</p>
                  ))}
                </div>
              </div>
              <div className="mt-4 pt-4 border-t border-white/5 flex items-center justify-between text-[11px] text-muted-foreground/60">
                <span>Calculated dynamically from live DB snapshots</span>
                <span className="flex items-center gap-1">
                  <Zap className="w-3.5 h-3.5 text-yellow-400 animate-pulse" />
                  Operations Analytics Agent
                </span>
              </div>
            </div>

            {/* AI Recommendations Card */}
            <div className="lg:col-span-5 glass rounded-xl p-6 border border-white/5 shadow-[var(--shadow-md)] flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 bg-yellow-500/15 text-yellow-400 rounded-lg">
                    <Zap className="w-5 h-5" />
                  </div>
                  <h3 className="font-semibold text-lg text-foreground">AI Optimization Advice</h3>
                </div>
                <div className="space-y-4">
                  {data.recommendations.map((rec, idx) => (
                    <div key={idx} className="flex gap-3 p-3 rounded-lg bg-white/[0.02] border border-white/5 hover:border-white/10 transition-all">
                      <span className="flex-shrink-0 flex items-center justify-center w-6 h-6 rounded-full bg-yellow-500/10 text-yellow-400 text-xs font-bold font-mono">
                        {idx + 1}
                      </span>
                      <p className="text-xs text-muted-foreground leading-relaxed mt-0.5">{rec}</p>
                    </div>
                  ))}
                </div>
              </div>
              <div className="mt-4 pt-4 border-t border-white/5 text-[11px] text-muted-foreground/40 text-center italic">
                *Actionable optimization tasks derived from supply & flow anomalies.
              </div>
            </div>
          </div>

          {/* Bottom Row: Scorecard & Insights */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            {/* Supplier Scorecard */}
            <div className="glass rounded-xl p-6 border border-white/5 shadow-[var(--shadow-md)]">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-emerald-500/15 text-emerald-400 rounded-lg">
                    <Truck className="w-5 h-5" />
                  </div>
                  <h3 className="font-semibold text-base text-foreground">Supplier Performance Index</h3>
                </div>
                <span className="text-xs text-muted-foreground/80">Ranked by Reliability</span>
              </div>
              <div className="overflow-x-auto">
                <table className="ops-table text-left text-xs min-w-full">
                  <thead>
                    <tr className="border-b border-white/5 text-muted-foreground">
                      <th className="py-2.5 px-3 font-semibold">Rank</th>
                      <th className="py-2.5 px-3 font-semibold">Supplier</th>
                      <th className="py-2.5 px-3 font-semibold text-center">Score</th>
                      <th className="py-2.5 px-3 font-semibold text-center">PO Count</th>
                      <th className="py-2.5 px-3 font-semibold text-right">Spend</th>
                      <th className="py-2.5 px-3 font-semibold text-center">Delays</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.supplier_scorecard.map((sup) => (
                      <tr key={sup.supplier_id} className="border-b border-white/5 hover:bg-white/[0.01] transition-all">
                        <td className="py-3 px-3 font-mono font-bold text-muted-foreground/80">#{sup.performance_rank}</td>
                        <td className="py-3 px-3">
                          <div className="font-medium text-foreground">{sup.supplier_name}</div>
                          <div className="text-[10px] text-muted-foreground">{sup.dealer_code} &bull; {sup.city || "N/A"}</div>
                        </td>
                        <td className="py-3 px-3 text-center">
                          <span className={cn(
                            "px-2 py-0.5 rounded font-mono font-bold border",
                            sup.reliability_score >= 4.5 ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/10" :
                            sup.reliability_score >= 3.8 ? "text-sky-400 bg-sky-500/10 border-sky-500/10" :
                            "text-amber-400 bg-amber-500/10 border-amber-500/10"
                          )}>
                            {sup.reliability_score.toFixed(1)} / 5.0
                          </span>
                        </td>
                        <td className="py-3 px-3 text-center font-medium">{sup.total_pos}</td>
                        <td className="py-3 px-3 text-right font-medium text-foreground">
                          {sup.total_spend > 0 ? `₹${sup.total_spend.toLocaleString()}` : "₹0"}
                        </td>
                        <td className="py-3 px-3 text-center">
                          {sup.delayed_pos_count > 0 ? (
                            <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-rose-500/10 text-rose-400 border border-rose-500/20 font-medium">
                              {sup.delayed_pos_count} Delayed
                            </span>
                          ) : (
                            <span className="text-[10px] text-muted-foreground/60">&mdash;</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Inventory Insights */}
            <div className="glass rounded-xl p-6 border border-white/5 shadow-[var(--shadow-md)]">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-indigo-500/15 text-indigo-400 rounded-lg">
                    <Layers className="w-5 h-5" />
                  </div>
                  <h3 className="font-semibold text-base text-foreground">Inventory Anomaly Predictions</h3>
                </div>
                <span className="text-xs text-muted-foreground/80">Predicted Shortages</span>
              </div>
              <div className="overflow-x-auto">
                <table className="ops-table text-left text-xs min-w-full">
                  <thead>
                    <tr className="border-b border-white/5 text-muted-foreground">
                      <th className="py-2.5 px-3 font-semibold">SKU / Item</th>
                      <th className="py-2.5 px-3 font-semibold text-center">Available Stock</th>
                      <th className="py-2.5 px-3 font-semibold text-center">Reorder Threshold</th>
                      <th className="py-2.5 px-3 font-semibold text-center">Status</th>
                      <th className="py-2.5 px-3 font-semibold text-center">Recommended Reorder</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.inventory_insights.map((item) => (
                      <tr key={item.sku} className="border-b border-white/5 hover:bg-white/[0.01] transition-all">
                        <td className="py-3 px-3">
                          <div className="font-medium text-foreground">{item.product_name}</div>
                          <div className="text-[10px] text-muted-foreground font-mono">{item.sku} &bull; {item.category || "N/A"}</div>
                        </td>
                        <td className="py-3 px-3 text-center font-mono font-medium">{item.available_stock}</td>
                        <td className="py-3 px-3 text-center font-mono text-muted-foreground/80">{item.reorder_threshold}</td>
                        <td className="py-3 px-3 text-center">
                          {item.predicted_shortage ? (
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-bold border border-rose-500/20 bg-rose-500/10 text-rose-400">
                              <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-ping" />
                              Shortage Risk
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-medium border border-emerald-500/20 bg-emerald-500/10 text-emerald-400">
                              Stable
                            </span>
                          )}
                        </td>
                        <td className="py-3 px-3 text-center font-semibold text-yellow-400">
                          {item.recommended_reorder_qty > 0 ? (
                            <span className="flex items-center justify-center gap-1">
                              <ArrowUpRight className="w-3.5 h-3.5" />
                              {item.recommended_reorder_qty} Units
                            </span>
                          ) : (
                            <span className="text-[10px] text-muted-foreground/40 font-normal">&mdash;</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <AlertCircle className="w-8 h-8 text-muted-foreground mb-3" />
          <p className="text-sm text-foreground">No operations data found.</p>
          <p className="text-xs text-muted-foreground mt-1">Run some order intake workflows to view analytics summaries.</p>
        </div>
      )}
    </>
  );
}
