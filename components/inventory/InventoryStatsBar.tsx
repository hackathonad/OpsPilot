"use client";

import type { InventoryStats, DealerStats } from "@/types/inventory";
import { formatCurrency } from "@/utils/stockStatus";
import {
  Package, Building2, AlertTriangle, XCircle,
  RefreshCw, TrendingUp, DollarSign, CheckCircle
} from "lucide-react";
import { cn } from "@/lib/utils";

interface InventoryStatsBarProps {
  inventoryStats: InventoryStats | null;
  dealerStats: DealerStats | null;
  loading?: boolean;
}

function StatCard({
  label,
  value,
  sub,
  icon: Icon,
  accent,
  loading,
}: {
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ElementType;
  accent: string;
  loading?: boolean;
}) {
  return (
    <div className="glass rounded-xl p-4 flex gap-4 items-start border border-white/5 hover:border-white/10 transition-all">
      <div className={cn("p-2.5 rounded-lg flex-shrink-0", accent)}>
        <Icon className="w-4 h-4" />
      </div>
      <div className="min-w-0">
        <p className="text-xs text-muted-foreground mb-1 truncate">{label}</p>
        {loading ? (
          <div className="skeleton h-6 w-16 rounded mb-1" />
        ) : (
          <p className="text-xl font-bold text-foreground leading-tight">{value}</p>
        )}
        {sub && !loading && (
          <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>
        )}
      </div>
    </div>
  );
}

export function InventoryStatsBar({
  inventoryStats: s,
  dealerStats: d,
  loading,
}: InventoryStatsBarProps) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3 mb-6">
      <div className="col-span-2 md:col-span-1 lg:col-span-1">
        <StatCard
          label="Total Products"
          value={s?.total_products ?? 0}
          icon={Package}
          accent="bg-indigo-500/15 text-indigo-400"
          loading={loading}
        />
      </div>
      <div className="col-span-2 md:col-span-1 lg:col-span-1">
        <StatCard
          label="Total Dealers"
          value={d?.total_dealers ?? 0}
          sub={d ? `${d.active_dealers} active` : undefined}
          icon={Building2}
          accent="bg-violet-500/15 text-violet-400"
          loading={loading}
        />
      </div>
      <div className="col-span-2 md:col-span-1 lg:col-span-1">
        <StatCard
          label="Low Stock"
          value={s?.low_stock_count ?? 0}
          icon={AlertTriangle}
          accent="bg-amber-500/15 text-amber-400"
          loading={loading}
        />
      </div>
      <div className="col-span-2 md:col-span-1 lg:col-span-1">
        <StatCard
          label="Critical"
          value={s?.critical_count ?? 0}
          icon={XCircle}
          accent="bg-orange-500/15 text-orange-400"
          loading={loading}
        />
      </div>
      <div className="col-span-2 md:col-span-1 lg:col-span-1">
        <StatCard
          label="Needs Reorder"
          value={s?.needs_reorder_count ?? 0}
          icon={RefreshCw}
          accent="bg-rose-500/15 text-rose-400"
          loading={loading}
        />
      </div>
      <div className="col-span-2 md:col-span-1 lg:col-span-1">
        <StatCard
          label="Restocked (7d)"
          value={s?.recently_restocked ?? 0}
          icon={CheckCircle}
          accent="bg-emerald-500/15 text-emerald-400"
          loading={loading}
        />
      </div>
      <div className="col-span-2 md:col-span-2 lg:col-span-2">
        <StatCard
          label="Inventory Value"
          value={s ? formatCurrency(s.total_inventory_value) : "—"}
          sub={d ? `Avg reliability: ${d.avg_reliability_score}/5` : undefined}
          icon={DollarSign}
          accent="bg-sky-500/15 text-sky-400"
          loading={loading}
        />
      </div>
    </div>
  );
}
