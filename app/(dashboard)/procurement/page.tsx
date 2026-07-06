"use client";

import { useEffect, useState, useCallback } from "react";
import {
  ShoppingCart, RefreshCw, Loader2, CheckCircle2,
  XCircle, ChevronRight, Clock, AlertTriangle, Eye,
  Mail, Building2, TrendingUp, Check, X, ShieldAlert,
  ArrowRight, Landmark, DollarSign, Calendar
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { purchaseOrderService, type PendingPurchaseOrder } from "@/services/purchaseOrderService";
import { cn } from "@/lib/utils";

// ── Helpers ──────────────────────────────────────────────────────────────────

const PRIORITY_COLORS = {
  low: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  medium: "text-amber-400 bg-amber-400/10 border-amber-400/20",
  high: "text-orange-400 bg-orange-400/10 border-orange-400/20",
  urgent: "text-rose-400 bg-rose-400/10 border-rose-400/20",
};

function formatCurrency(amount: number) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export default function ProcurementPage() {
  const [pendingPOs, setPendingPOs] = useState<PendingPurchaseOrder[]>([]);
  const [selectedPO, setSelectedPO] = useState<PendingPurchaseOrder | null>(null);
  const [loading, setLoading] = useState(true);
  const [actioningId, setActioningId] = useState<number | null>(null);
  const [comments, setComments] = useState("");
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Load Pending Purchase Orders
  const loadPendingPOs = useCallback(async () => {
    try {
      setLoading(true);
      const pos = await purchaseOrderService.getPendingApprovals();
      setPendingPOs(pos);
    } catch (e) {
      console.error("Failed to load pending purchase orders", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadPendingPOs();
  }, [loadPendingPOs]);

  // Handle Approve PO
  const handleApprove = async (poId: number) => {
    setActioningId(poId);
    try {
      const res = await purchaseOrderService.approvePurchaseOrder(poId, comments || "Approved by Owner");
      if (res.success) {
        setSuccessMsg(`Approved Purchase Order!`);
        setSelectedPO(null);
        setComments("");
        setTimeout(() => setSuccessMsg(null), 3000);
        await loadPendingPOs();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setActioningId(null);
    }
  };

  // Handle Reject PO
  const handleReject = async (poId: number) => {
    setActioningId(poId);
    try {
      const res = await purchaseOrderService.rejectPurchaseOrder(poId, comments || "Rejected by Owner");
      if (res.success) {
        setSuccessMsg(`Rejected Purchase Order.`);
        setSelectedPO(null);
        setComments("");
        setTimeout(() => setSuccessMsg(null), 3000);
        await loadPendingPOs();
      }
    } catch (e) {
      console.error(e);
    } finally {
      setActioningId(null);
    }
  };

  // Stats calculation
  const totalOutstanding = pendingPOs.reduce((acc, po) => acc + po.total_amount, 0);
  const urgentCount = pendingPOs.filter((po) => po.priority === "urgent" || po.priority === "high").length;
  const pendingCount = pendingPOs.length;

  return (
    <>
      <PageHeader
        title="Procurement Approvals"
        description="Review auto-generated purchase orders, inspect dealer quotes, read drafted communication emails, and authorize supplier workflows."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Procurement" }]}
        actions={
          <button
            onClick={loadPendingPOs}
            className="flex items-center justify-center w-9 h-9 rounded-lg border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
          >
            <RefreshCw className={cn("w-4 h-4", loading && "animate-spin")} />
          </button>
        }
      />

      {successMsg && (
        <div className="mb-6 p-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-400 text-sm flex items-center gap-3 animate-in fade-in duration-300">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* KPI Stats cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-8">
        <div className="glass rounded-xl p-5 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Pending Approvals</p>
            <p className="text-3xl font-bold mt-1 text-foreground">{pendingCount}</p>
          </div>
          <div className="p-3 rounded-lg bg-indigo-500/10 text-indigo-400">
            <ShoppingCart className="w-5 h-5" />
          </div>
        </div>
        <div className="glass rounded-xl p-5 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Outstanding Value</p>
            <p className="text-3xl font-bold mt-1 text-foreground">{formatCurrency(totalOutstanding)}</p>
          </div>
          <div className="p-3 rounded-lg bg-violet-500/10 text-violet-400">
            <DollarSign className="w-5 h-5" />
          </div>
        </div>
        <div className="glass rounded-xl p-5 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">High/Urgent Actions</p>
            <p className="text-3xl font-bold mt-1 text-rose-400">{urgentCount}</p>
          </div>
          <div className="p-3 rounded-lg bg-rose-500/10 text-rose-400">
            <ShieldAlert className="w-5 h-5" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Main List */}
        <div className={cn("glass border border-white/5 rounded-xl overflow-hidden", selectedPO ? "lg:col-span-7" : "lg:col-span-12")}>
          <div className="px-5 py-4 border-b border-white/5 bg-white/2">
            <h3 className="font-semibold text-foreground text-sm flex items-center gap-2">
              <Landmark className="w-4 h-4 text-indigo-400" />
              Pending PO Approvals Queue
            </h3>
          </div>

          {loading ? (
            <div className="p-12 flex flex-col items-center justify-center text-muted-foreground">
              <Loader2 className="w-8 h-8 animate-spin text-indigo-400 mb-2" />
              <p className="text-xs">Fetching pending purchase orders...</p>
            </div>
          ) : pendingPOs.length === 0 ? (
            <div className="text-center py-20 text-muted-foreground">
              <ShoppingCart className="w-10 h-10 mx-auto mb-3 opacity-20 text-indigo-400" />
              <p className="font-semibold text-foreground text-sm">No pending approvals</p>
              <p className="text-xs text-muted-foreground/60 max-w-sm mx-auto mt-1">
                When the inventory agent determines stock is low, the procurement agent will automatically place purchase orders in this queue.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-white/5 text-[11px] text-muted-foreground uppercase tracking-wider bg-white/1">
                    <th className="py-3 px-5">PO Number</th>
                    <th className="py-3 px-5">Supplier</th>
                    <th className="py-3 px-5">Estimated Cost</th>
                    <th className="py-3 px-5">Priority</th>
                    <th className="py-3 px-5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {pendingPOs.map((po) => {
                    const isRowSelected = selectedPO?.id === po.id;
                    return (
                      <tr
                        key={po.id}
                        className={cn(
                          "text-xs transition-colors hover:bg-white/2",
                          isRowSelected && "bg-indigo-500/5 hover:bg-indigo-500/5"
                        )}
                      >
                        <td className="py-3.5 px-5 font-semibold text-foreground font-mono">
                          {po.po_number}
                        </td>
                        <td className="py-3.5 px-5">
                          <div className="flex items-center gap-2">
                            <Building2 className="w-3.5 h-3.5 text-muted-foreground/60" />
                            <span className="font-medium text-foreground/90">{po.supplier_name}</span>
                          </div>
                        </td>
                        <td className="py-3.5 px-5 font-medium text-foreground">
                          {formatCurrency(po.total_amount)}
                        </td>
                        <td className="py-3.5 px-5">
                          <span className={cn(
                            "text-[10px] px-2 py-0.5 rounded-full border uppercase tracking-wider font-semibold",
                            PRIORITY_COLORS[po.priority] || PRIORITY_COLORS.medium
                          )}>
                            {po.priority}
                          </span>
                        </td>
                        <td className="py-3.5 px-5 text-right space-x-1 whitespace-nowrap">
                          <button
                            onClick={() => setSelectedPO(po)}
                            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-white/10 bg-white/5 hover:bg-white/10 text-muted-foreground hover:text-foreground transition-all"
                            title="Inspect items & drafted email copy"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            Details
                          </button>
                          <button
                            onClick={() => handleApprove(po.id)}
                            disabled={actioningId !== null}
                            className="inline-flex items-center justify-center w-8 h-8 rounded-lg bg-emerald-500/10 hover:bg-emerald-500 text-emerald-400 hover:text-white transition-all disabled:opacity-50"
                            title="Quick Approve"
                          >
                            <Check className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleReject(po.id)}
                            disabled={actioningId !== null}
                            className="inline-flex items-center justify-center w-8 h-8 rounded-lg bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white transition-all disabled:opacity-50"
                            title="Quick Reject"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Selected Details Side Card */}
        {selectedPO && (
          <div className="lg:col-span-5 glass border border-white/5 rounded-xl p-5 space-y-5 animate-in fade-in slide-in-from-right-3 duration-300">
            <div className="flex items-start justify-between pb-3 border-b border-white/5">
              <div>
                <h4 className="font-bold text-base text-foreground font-mono">{selectedPO.po_number}</h4>
                <p className="text-xs text-muted-foreground mt-0.5">Submitted for Approval</p>
              </div>
              <button
                onClick={() => setSelectedPO(null)}
                className="text-muted-foreground hover:text-foreground p-1 hover:bg-white/5 rounded transition-all"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* PO Line Items */}
            <div className="space-y-2">
              <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">Purchase Items</span>
              <div className="space-y-2">
                {selectedPO.items.map((item, idx) => (
                  <div key={idx} className="flex justify-between items-center p-3 rounded-lg bg-black/35 border border-white/5">
                    <div>
                      <p className="font-medium text-xs text-foreground">{item.product_name}</p>
                      <p className="text-[10px] text-muted-foreground/60 mt-0.5">SKU: {item.sku}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-xs text-foreground">{formatCurrency(item.total_price)}</p>
                      <p className="text-[10px] text-muted-foreground/60 mt-0.5">{item.quantity} units @ {formatCurrency(item.unit_price)}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* expected delivery and stats */}
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-3 bg-white/2 border border-white/5 rounded-lg flex items-center gap-3.5">
                <Calendar className="w-4 h-4 text-violet-400" />
                <div>
                  <span className="text-muted-foreground/60 block text-[9px] uppercase font-bold">Delivery Date</span>
                  <span className="font-medium text-foreground">
                    {selectedPO.expected_delivery ? new Date(selectedPO.expected_delivery).toLocaleDateString() : "7 days"}
                  </span>
                </div>
              </div>
              <div className="p-3 bg-white/2 border border-white/5 rounded-lg flex items-center gap-3.5">
                <Landmark className="w-4 h-4 text-indigo-400" />
                <div>
                  <span className="text-muted-foreground/60 block text-[9px] uppercase font-bold">Total Cost</span>
                  <span className="font-semibold text-foreground">{formatCurrency(selectedPO.total_amount)}</span>
                </div>
              </div>
            </div>

            {/* Drafted Email Section */}
            {selectedPO.drafted_email && (
              <div className="space-y-2">
                <div className="flex items-center gap-1.5 text-indigo-300">
                  <Mail className="w-3.5 h-3.5" />
                  <span className="text-[10px] uppercase font-bold tracking-wider">Drafted Supplier Communication</span>
                </div>
                <div className="p-3 bg-black/40 border border-white/5 rounded-lg text-xs leading-relaxed text-muted-foreground font-mono whitespace-pre-line max-h-52 overflow-y-auto pr-1">
                  {selectedPO.drafted_email}
                </div>
              </div>
            )}

            {/* Decision Comments Input */}
            <div className="space-y-2">
              <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">Approval Notes / Comments</span>
              <textarea
                value={comments}
                onChange={(e) => setComments(e.target.value)}
                placeholder="Enter comments (e.g. Price verified, supplier approved...)"
                rows={3}
                className="w-full px-3 py-2 rounded-lg text-xs bg-black/35 border border-white/10 text-foreground placeholder:text-muted-foreground focus:outline-none focus:border-indigo-500 transition-all resize-none"
              />
            </div>

            {/* Action buttons */}
            <div className="flex gap-2">
              <button
                onClick={() => handleReject(selectedPO.id)}
                disabled={actioningId !== null}
                className="flex-1 inline-flex items-center justify-center gap-1.5 h-9 rounded-lg text-xs font-semibold bg-rose-500/10 hover:bg-rose-500 text-rose-400 hover:text-white transition-all disabled:opacity-50"
              >
                {actioningId === selectedPO.id ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <><X className="w-4 h-4" />Reject Request</>
                )}
              </button>
              <button
                onClick={() => handleApprove(selectedPO.id)}
                disabled={actioningId !== null}
                className="flex-1 inline-flex items-center justify-center gap-1.5 h-9 rounded-lg text-xs font-semibold bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white transition-all shadow-md shadow-indigo-500/10 disabled:opacity-50"
              >
                {actioningId === selectedPO.id ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <><Check className="w-4 h-4" />Authorize PO</>
                )}
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
