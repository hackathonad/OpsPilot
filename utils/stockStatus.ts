/**
 * Stock status helper utilities.
 * All stock status logic lives here — never hardcoded in components.
 */

import type { StockStatus } from "@/types/inventory";

export function calculateStockStatus(
  availableStock: number,
  reorderThreshold: number
): StockStatus {
  if (availableStock <= 0) return "out_of_stock";
  if (availableStock <= reorderThreshold * 0.4) return "critical";
  if (availableStock <= reorderThreshold) return "low_stock";
  return "healthy";
}

export function getStatusLabel(status: StockStatus): string {
  const labels: Record<StockStatus, string> = {
    healthy: "Healthy",
    low_stock: "Low Stock",
    critical: "Critical",
    out_of_stock: "Out of Stock",
  };
  return labels[status] ?? status;
}

export function getStatusColor(status: StockStatus): string {
  const colors: Record<StockStatus, string> = {
    healthy: "text-emerald-400 bg-emerald-400/10 border-emerald-400/30",
    low_stock: "text-amber-400 bg-amber-400/10 border-amber-400/30",
    critical: "text-orange-400 bg-orange-400/10 border-orange-400/30",
    out_of_stock: "text-red-400 bg-red-400/10 border-red-400/30",
  };
  return colors[status] ?? "text-slate-400 bg-slate-400/10 border-slate-400/30";
}

export function getStatusDot(status: StockStatus): string {
  const dots: Record<StockStatus, string> = {
    healthy: "bg-emerald-400",
    low_stock: "bg-amber-400",
    critical: "bg-orange-400",
    out_of_stock: "bg-red-400",
  };
  return dots[status] ?? "bg-slate-400";
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatDate(dateStr: string | null): string {
  if (!dateStr) return "—";
  return new Date(dateStr).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function getReliabilityColor(score: number): string {
  if (score >= 4.5) return "text-emerald-400";
  if (score >= 4.0) return "text-amber-400";
  if (score >= 3.5) return "text-orange-400";
  return "text-red-400";
}
