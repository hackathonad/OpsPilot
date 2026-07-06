"use client";

import { ChevronUp, ChevronDown, ChevronsUpDown, ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";
import type { InventoryItem, InventoryFilters } from "@/types/inventory";
import {
  getStatusLabel, getStatusColor, getStatusDot,
  formatCurrency, formatDate
} from "@/utils/stockStatus";

interface InventoryTableProps {
  items: InventoryItem[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
  loading: boolean;
  filters: InventoryFilters;
  onSort: (col: string) => void;
  onPageChange: (p: number) => void;
  onRowClick: (item: InventoryItem) => void;
}

const COLUMNS = [
  { key: "product_name", label: "Product" },
  { key: "sku", label: "SKU" },
  { key: "category", label: "Category" },
  { key: "available_stock", label: "Available" },
  { key: "quantity_on_hand", label: "On Hand" },
  { key: "quantity_reserved", label: "Reserved" },
  { key: "reorder_threshold", label: "Reorder At" },
  { key: "unit_price", label: "Unit Price" },
  { key: "status", label: "Status" },
  { key: "dealer", label: "Dealer" },
  { key: "last_restocked_date", label: "Last Restocked" },
];

function SortIcon({ col, filters }: { col: string; filters: InventoryFilters }) {
  if (filters.sort_by !== col)
    return <ChevronsUpDown className="w-3 h-3 text-muted-foreground/50 ml-1" />;
  return filters.sort_order === "asc"
    ? <ChevronUp className="w-3 h-3 text-indigo-400 ml-1" />
    : <ChevronDown className="w-3 h-3 text-indigo-400 ml-1" />;
}

function SkeletonRow() {
  return (
    <tr className="border-b border-white/5">
      {COLUMNS.map((c) => (
        <td key={c.key} className="px-4 py-3">
          <div className="skeleton h-4 rounded w-full max-w-[120px]" />
        </td>
      ))}
    </tr>
  );
}

export function InventoryTable({
  items, total, page, pageSize, totalPages,
  loading, filters, onSort, onPageChange, onRowClick,
}: InventoryTableProps) {
  const start = (page - 1) * pageSize + 1;
  const end = Math.min(page * pageSize, total);

  return (
    <div className="glass rounded-xl border border-white/5 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-white/10 bg-white/2">
              {COLUMNS.map((col) => (
                <th
                  key={col.key}
                  onClick={() => onSort(col.key)}
                  className={cn(
                    "px-4 py-3 text-left text-xs font-medium text-muted-foreground",
                    "whitespace-nowrap cursor-pointer select-none hover:text-foreground transition-colors",
                    "group"
                  )}
                >
                  <span className="inline-flex items-center">
                    {col.label}
                    <SortIcon col={col.key} filters={filters} />
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading
              ? Array.from({ length: 8 }).map((_, i) => <SkeletonRow key={i} />)
              : items.length === 0
              ? (
                <tr>
                  <td colSpan={COLUMNS.length} className="py-16 text-center text-muted-foreground">
                    No inventory items match your filters.
                  </td>
                </tr>
              )
              : items.map((item) => (
                <tr
                  key={item.id}
                  onClick={() => onRowClick(item)}
                  className={cn(
                    "border-b border-white/5 cursor-pointer transition-all",
                    "hover:bg-white/3 hover:border-indigo-500/20"
                  )}
                >
                  {/* Product Name */}
                  <td className="px-4 py-3">
                    <div className="font-medium text-foreground truncate max-w-[180px]">
                      {item.product_name}
                    </div>
                    <div className="text-xs text-muted-foreground">{item.product_id}</div>
                  </td>

                  {/* SKU */}
                  <td className="px-4 py-3">
                    <code className="text-xs bg-white/5 px-1.5 py-0.5 rounded text-indigo-300">
                      {item.sku}
                    </code>
                  </td>

                  {/* Category */}
                  <td className="px-4 py-3">
                    <span className="text-xs px-2 py-0.5 rounded-full border border-white/10 bg-white/5 text-muted-foreground">
                      {item.category ?? "—"}
                    </span>
                  </td>

                  {/* Available */}
                  <td className="px-4 py-3">
                    <span className={cn(
                      "font-semibold text-base",
                      item.available_stock <= 0 ? "text-red-400" :
                      item.available_stock <= item.reorder_threshold ? "text-amber-400" :
                      "text-foreground"
                    )}>
                      {item.available_stock}
                    </span>
                    <span className="text-xs text-muted-foreground ml-1">{item.unit}</span>
                  </td>

                  {/* On Hand */}
                  <td className="px-4 py-3 text-foreground/80">{item.quantity_on_hand}</td>

                  {/* Reserved */}
                  <td className="px-4 py-3 text-muted-foreground">{item.quantity_reserved}</td>

                  {/* Reorder At */}
                  <td className="px-4 py-3 text-muted-foreground">{item.reorder_threshold}</td>

                  {/* Unit Price */}
                  <td className="px-4 py-3 font-medium">{formatCurrency(item.unit_price)}</td>

                  {/* Status */}
                  <td className="px-4 py-3">
                    <span className={cn(
                      "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs border font-medium",
                      getStatusColor(item.status)
                    )}>
                      <span className={cn("w-1.5 h-1.5 rounded-full", getStatusDot(item.status))} />
                      {getStatusLabel(item.status)}
                    </span>
                  </td>

                  {/* Dealer */}
                  <td className="px-4 py-3">
                    <div className="text-xs text-foreground/80 truncate max-w-[120px]">
                      {item.dealer?.name ?? "—"}
                    </div>
                    {item.dealer?.city && (
                      <div className="text-xs text-muted-foreground">{item.dealer.city}</div>
                    )}
                  </td>

                  {/* Last Restocked */}
                  <td className="px-4 py-3 text-xs text-muted-foreground whitespace-nowrap">
                    {formatDate(item.last_restocked_date)}
                  </td>
                </tr>
              ))
            }
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {!loading && total > 0 && (
        <div className="px-4 py-3 border-t border-white/5 flex items-center justify-between gap-4">
          <span className="text-xs text-muted-foreground">
            Showing {start}–{end} of {total} products
          </span>
          <div className="flex items-center gap-1">
            <button
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="p-1.5 rounded-lg hover:bg-white/5 disabled:opacity-30 disabled:cursor-not-allowed transition-all"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => {
              const p = i + 1;
              return (
                <button
                  key={p}
                  onClick={() => onPageChange(p)}
                  className={cn(
                    "w-7 h-7 rounded-lg text-xs font-medium transition-all",
                    p === page
                      ? "bg-indigo-500/20 border border-indigo-500/40 text-indigo-400"
                      : "hover:bg-white/5 text-muted-foreground"
                  )}
                >
                  {p}
                </button>
              );
            })}
            <button
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="p-1.5 rounded-lg hover:bg-white/5 disabled:opacity-30 disabled:cursor-not-allowed transition-all"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
