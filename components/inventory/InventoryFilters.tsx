"use client";

import { useEffect, useState } from "react";
import { Search, SlidersHorizontal, X, ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";
import type { InventoryFilters, StockStatus } from "@/types/inventory";
import type { DealerProfile } from "@/types/inventory";

interface InventoryFiltersProps {
  filters: InventoryFilters;
  categories: string[];
  dealers: DealerProfile[];
  onChange: (f: Partial<InventoryFilters>) => void;
  onReset: () => void;
}

const STATUS_OPTIONS: { label: string; value: StockStatus | "" }[] = [
  { label: "All Statuses", value: "" },
  { label: "Healthy", value: "healthy" },
  { label: "Low Stock", value: "low_stock" },
  { label: "Critical", value: "critical" },
  { label: "Out of Stock", value: "out_of_stock" },
];

function Select({
  value,
  onChange,
  options,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  options: { label: string; value: string }[];
  placeholder?: string;
}) {
  return (
    <div className="relative">
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={cn(
          "appearance-none h-9 pl-3 pr-8 rounded-lg text-sm bg-white/5 border border-white/10",
          "text-foreground focus:outline-none focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500",
          "transition-all cursor-pointer hover:border-white/20",
          !value && "text-muted-foreground"
        )}
      >
        {placeholder && <option value="">{placeholder}</option>}
        {options.map((o) => (
          <option key={o.value} value={o.value} className="bg-[hsl(222,47%,8%)]">
            {o.label}
          </option>
        ))}
      </select>
      <ChevronDown className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground pointer-events-none" />
    </div>
  );
}

export function InventoryFilters({
  filters,
  categories,
  dealers,
  onChange,
  onReset,
}: InventoryFiltersProps) {
  const [searchVal, setSearchVal] = useState(filters.search ?? "");

  // Debounce search
  useEffect(() => {
    const t = setTimeout(() => {
      if (searchVal !== filters.search) onChange({ search: searchVal, page: 1 });
    }, 300);
    return () => clearTimeout(t);
  }, [searchVal]);

  const hasActiveFilters =
    !!filters.search ||
    !!filters.category ||
    !!filters.dealer_id ||
    !!filters.status ||
    filters.needs_reorder !== undefined;

  return (
    <div className="flex flex-col sm:flex-row gap-3 mb-5">
      {/* Search */}
      <div className="relative flex-1 max-w-sm">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
        <input
          type="text"
          placeholder="Search by name, SKU, category…"
          value={searchVal}
          onChange={(e) => setSearchVal(e.target.value)}
          className={cn(
            "w-full h-9 pl-9 pr-4 rounded-lg text-sm bg-white/5 border border-white/10",
            "text-foreground placeholder:text-muted-foreground",
            "focus:outline-none focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500 transition-all"
          )}
        />
        {searchVal && (
          <button
            onClick={() => { setSearchVal(""); onChange({ search: "", page: 1 }); }}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {/* Filter row */}
      <div className="flex flex-wrap gap-2 items-center">
        <Select
          value={filters.category ?? ""}
          onChange={(v) => onChange({ category: v || undefined, page: 1 })}
          placeholder="All Categories"
          options={categories.map((c) => ({ label: c, value: c }))}
        />

        <Select
          value={filters.dealer_id ? String(filters.dealer_id) : ""}
          onChange={(v) => onChange({ dealer_id: v ? Number(v) : undefined, page: 1 })}
          placeholder="All Dealers"
          options={dealers.map((d) => ({ label: d.name, value: String(d.id) }))}
        />

        <Select
          value={filters.status ?? ""}
          onChange={(v) => onChange({ status: (v as StockStatus) || undefined, page: 1 })}
          placeholder="All Statuses"
          options={STATUS_OPTIONS.filter((o) => o.value !== "")}
        />

        {/* Low stock quick filter */}
        <button
          onClick={() =>
            onChange({ needs_reorder: filters.needs_reorder ? undefined : true, page: 1 })
          }
          className={cn(
            "h-9 px-3 rounded-lg text-sm border transition-all flex items-center gap-1.5",
            filters.needs_reorder
              ? "bg-rose-500/20 border-rose-500/40 text-rose-400"
              : "bg-white/5 border-white/10 text-muted-foreground hover:border-white/20"
          )}
        >
          <SlidersHorizontal className="w-3.5 h-3.5" />
          Needs Reorder
        </button>

        {hasActiveFilters && (
          <button
            onClick={onReset}
            className="h-9 px-3 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all flex items-center gap-1.5"
          >
            <X className="w-3.5 h-3.5" />
            Clear
          </button>
        )}
      </div>
    </div>
  );
}
