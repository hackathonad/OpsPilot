"use client";

import { useEffect, useState } from "react";
import {
  X, Package, Building2, Clock, CreditCard,
  Star, History, ShoppingCart, Brain, RefreshCw,
  TrendingUp, TrendingDown, Minus, Calendar
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { InventoryItem, InventoryHistoryRecord } from "@/types/inventory";
import {
  getStatusLabel, getStatusColor, getStatusDot,
  formatCurrency, formatDate, getReliabilityColor
} from "@/utils/stockStatus";
import { inventoryService } from "@/services/inventoryService";

interface ProductDrawerProps {
  item: InventoryItem | null;
  open: boolean;
  onClose: () => void;
}

type DrawerTab = "details" | "dealer" | "history" | "future";

function TabButton({
  active, onClick, children,
}: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "px-4 py-2 text-sm font-medium border-b-2 transition-all whitespace-nowrap",
        active
          ? "border-indigo-500 text-indigo-400"
          : "border-transparent text-muted-foreground hover:text-foreground"
      )}
    >
      {children}
    </button>
  );
}

function InfoRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between items-start gap-4 py-2.5 border-b border-white/5 last:border-0">
      <span className="text-xs text-muted-foreground flex-shrink-0">{label}</span>
      <span className="text-sm text-right text-foreground/90">{value}</span>
    </div>
  );
}

function HistoryDeltaIcon({ delta }: { delta: number }) {
  if (delta > 0) return <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />;
  if (delta < 0) return <TrendingDown className="w-3.5 h-3.5 text-red-400" />;
  return <Minus className="w-3.5 h-3.5 text-muted-foreground" />;
}

export function ProductDrawer({ item, open, onClose }: ProductDrawerProps) {
  const [activeTab, setActiveTab] = useState<DrawerTab>("details");
  const [history, setHistory] = useState<InventoryHistoryRecord[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  useEffect(() => {
    if (item) setActiveTab("details");
  }, [item?.id]);

  useEffect(() => {
    if (activeTab === "history" && item) {
      setHistoryLoading(true);
      inventoryService.getHistory(item.id).then((h) => {
        setHistory(h);
        setHistoryLoading(false);
      }).catch(() => setHistoryLoading(false));
    }
  }, [activeTab, item?.id]);

  // Close on Escape
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  return (
    <>
      {/* Backdrop */}
      <div
        className={cn(
          "fixed inset-0 bg-black/60 backdrop-blur-sm z-40 transition-opacity",
          open ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        )}
        onClick={onClose}
      />

      {/* Drawer panel */}
      <div
        className={cn(
          "fixed right-0 top-0 h-full w-full max-w-[520px] z-50",
          "bg-[hsl(222,47%,7%)] border-l border-white/10 shadow-2xl",
          "flex flex-col transition-transform duration-300 ease-in-out",
          open ? "translate-x-0" : "translate-x-full"
        )}
      >
        {/* Header */}
        <div className="flex items-start justify-between p-6 border-b border-white/10">
          <div className="flex-1 min-w-0 pr-4">
            <div className="flex items-center gap-2 mb-1">
              <code className="text-xs bg-indigo-500/15 text-indigo-400 px-2 py-0.5 rounded">
                {item?.sku}
              </code>
              {item && (
                <span className={cn(
                  "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs border font-medium",
                  getStatusColor(item.status)
                )}>
                  <span className={cn("w-1.5 h-1.5 rounded-full", getStatusDot(item.status))} />
                  {getStatusLabel(item.status)}
                </span>
              )}
            </div>
            <h2 className="text-lg font-semibold text-foreground leading-tight">
              {item?.product_name}
            </h2>
            <p className="text-xs text-muted-foreground mt-0.5">{item?.product_id} · {item?.category}</p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-white/5 text-muted-foreground hover:text-foreground transition-all flex-shrink-0"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Stock summary strip */}
        {item && (
          <div className="grid grid-cols-3 border-b border-white/5 divide-x divide-white/5">
            {[
              { label: "Available", value: item.available_stock, unit: item.unit },
              { label: "On Hand", value: item.quantity_on_hand, unit: item.unit },
              { label: "Reserved", value: item.quantity_reserved, unit: item.unit },
            ].map(({ label, value, unit }) => (
              <div key={label} className="py-3 px-4 text-center">
                <p className="text-xs text-muted-foreground mb-0.5">{label}</p>
                <p className="text-xl font-bold text-foreground">{value}</p>
                <p className="text-xs text-muted-foreground">{unit}</p>
              </div>
            ))}
          </div>
        )}

        {/* Tabs */}
        <div className="flex border-b border-white/5 overflow-x-auto px-2">
          <TabButton active={activeTab === "details"} onClick={() => setActiveTab("details")}>
            <span className="flex items-center gap-1.5"><Package className="w-3.5 h-3.5" />Details</span>
          </TabButton>
          <TabButton active={activeTab === "dealer"} onClick={() => setActiveTab("dealer")}>
            <span className="flex items-center gap-1.5"><Building2 className="w-3.5 h-3.5" />Dealer</span>
          </TabButton>
          <TabButton active={activeTab === "history"} onClick={() => setActiveTab("history")}>
            <span className="flex items-center gap-1.5"><History className="w-3.5 h-3.5" />History</span>
          </TabButton>
          <TabButton active={activeTab === "future"} onClick={() => setActiveTab("future")}>
            <span className="flex items-center gap-1.5"><Brain className="w-3.5 h-3.5" />AI & POs</span>
          </TabButton>
        </div>

        {/* Tab Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {activeTab === "details" && item && (
            <div>
              <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
                Inventory Information
              </h3>
              <div className="mb-6">
                <InfoRow label="Unit Price" value={formatCurrency(item.unit_price)} />
                <InfoRow label="Reorder Threshold" value={`${item.reorder_threshold} ${item.unit}`} />
                <InfoRow label="Needs Reorder" value={
                  item.needs_reorder
                    ? <span className="text-rose-400 flex items-center gap-1"><RefreshCw className="w-3.5 h-3.5" />Yes</span>
                    : <span className="text-emerald-400">No</span>
                } />
                <InfoRow
                  label="Last Restocked"
                  value={
                    <span className="flex items-center gap-1.5">
                      <Calendar className="w-3.5 h-3.5 text-muted-foreground" />
                      {formatDate(item.last_restocked_date)}
                    </span>
                  }
                />
                <InfoRow label="Total Value" value={formatCurrency(item.available_stock * item.unit_price)} />
                <InfoRow label="Created" value={formatDate(item.created_at)} />
              </div>

              {/* Stock health bar */}
              <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
                Stock Health
              </h3>
              <div className="space-y-2">
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>Available vs. Threshold</span>
                  <span>{item.available_stock} / {item.reorder_threshold}</span>
                </div>
                <div className="h-2 rounded-full bg-white/5 overflow-hidden">
                  <div
                    className={cn(
                      "h-full rounded-full transition-all",
                      item.status === "healthy" ? "bg-emerald-500" :
                      item.status === "low_stock" ? "bg-amber-500" :
                      item.status === "critical" ? "bg-orange-500" : "bg-red-500"
                    )}
                    style={{
                      width: `${Math.min(100, (item.available_stock / Math.max(item.reorder_threshold * 2, 1)) * 100)}%`
                    }}
                  />
                </div>
              </div>
            </div>
          )}

          {activeTab === "dealer" && item?.dealer && (
            <div>
              <div className="flex items-start gap-4 mb-5 p-4 glass rounded-xl border border-white/5">
                <div className="w-10 h-10 rounded-full bg-indigo-500/20 flex items-center justify-center flex-shrink-0">
                  <Building2 className="w-5 h-5 text-indigo-400" />
                </div>
                <div>
                  <h3 className="font-semibold text-foreground">{item.dealer.name}</h3>
                  <p className="text-xs text-muted-foreground">{item.dealer.city}</p>
                  {item.dealer.contact_email && (
                    <a href={`mailto:${item.dealer.contact_email}`}
                      className="text-xs text-indigo-400 hover:underline mt-0.5 block">
                      {item.dealer.contact_email}
                    </a>
                  )}
                </div>
              </div>

              <div className="space-y-0 mb-5">
                <InfoRow label="Dealer Code" value={
                  <code className="text-xs bg-white/5 px-1.5 py-0.5 rounded">{item.dealer.dealer_code}</code>
                } />
                <InfoRow label="Avg Lead Time" value={
                  <span className="flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-muted-foreground" />
                    {item.dealer.avg_lead_time_days} days
                  </span>
                } />
                <InfoRow label="Payment Terms" value={
                  <span className="flex items-center gap-1.5">
                    <CreditCard className="w-3.5 h-3.5 text-muted-foreground" />
                    {item.dealer.payment_terms}
                  </span>
                } />
                <InfoRow label="Reliability Score" value={
                  <span className={cn("flex items-center gap-1.5 font-semibold", getReliabilityColor(item.dealer.reliability_score ?? 0))}>
                    <Star className="w-3.5 h-3.5" />
                    {item.dealer.reliability_score?.toFixed(1)} / 5.0
                  </span>
                } />
              </div>
            </div>
          )}

          {activeTab === "dealer" && !item?.dealer && (
            <p className="text-muted-foreground text-sm">No dealer assigned to this product.</p>
          )}

          {activeTab === "history" && (
            <div>
              {historyLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <div key={i} className="skeleton h-14 rounded-lg" />
                  ))}
                </div>
              ) : history.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <History className="w-8 h-8 mx-auto mb-3 opacity-30" />
                  <p className="text-sm">No history records yet.</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {history.map((record) => (
                    <div key={record.id}
                      className="flex items-start gap-3 p-3 rounded-lg border border-white/5 bg-white/2 hover:border-white/10 transition-all">
                      <div className="mt-0.5">
                        <HistoryDeltaIcon delta={record.quantity_delta} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-medium text-foreground capitalize">
                            {record.change_type.replace("_", " ")}
                          </span>
                          <span className={cn(
                            "text-xs font-bold",
                            record.quantity_delta > 0 ? "text-emerald-400" :
                            record.quantity_delta < 0 ? "text-red-400" : "text-muted-foreground"
                          )}>
                            {record.quantity_delta > 0 ? "+" : ""}{record.quantity_delta}
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          {record.old_quantity} → {record.new_quantity} units
                        </p>
                        {record.notes && (
                          <p className="text-xs text-muted-foreground/70 mt-0.5 truncate">{record.notes}</p>
                        )}
                        <p className="text-xs text-muted-foreground/50 mt-1">
                          {formatDate(record.created_at)} · {record.changed_by ?? "system"}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === "future" && (
            <div className="space-y-4">
              {/* Purchase Orders placeholder */}
              <div className="p-4 rounded-xl border border-dashed border-indigo-500/20 bg-indigo-500/5">
                <div className="flex items-center gap-2.5 mb-2">
                  <ShoppingCart className="w-4 h-4 text-indigo-400" />
                  <h3 className="text-sm font-medium text-indigo-300">Purchase Orders</h3>
                  <span className="text-xs px-1.5 py-0.5 bg-indigo-500/20 text-indigo-400 rounded">Coming Soon</span>
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  Active and draft purchase orders for this product will appear here.
                  The Procurement Agent will automatically generate PO recommendations based on stock levels.
                </p>
              </div>

              {/* AI Recommendations placeholder */}
              <div className="p-4 rounded-xl border border-dashed border-violet-500/20 bg-violet-500/5">
                <div className="flex items-center gap-2.5 mb-2">
                  <Brain className="w-4 h-4 text-violet-400" />
                  <h3 className="text-sm font-medium text-violet-300">AI Recommendations</h3>
                  <span className="text-xs px-1.5 py-0.5 bg-violet-500/20 text-violet-400 rounded">Coming Soon</span>
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  The Inventory AI Agent will analyze demand patterns, dealer lead times, and stock velocity
                  to generate smart reorder recommendations, optimal quantities, and timing suggestions.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
