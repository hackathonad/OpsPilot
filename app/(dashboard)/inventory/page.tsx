"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw, Download } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { InventoryStatsBar } from "@/components/inventory/InventoryStatsBar";
import { InventoryFilters } from "@/components/inventory/InventoryFilters";
import { InventoryTable } from "@/components/inventory/InventoryTable";
import { ProductDrawer } from "@/components/inventory/ProductDrawer";
import { inventoryService } from "@/services/inventoryService";
import { dealerService } from "@/services/dealerService";
import type {
  InventoryItem, InventoryStats, DealerProfile, DealerStats,
  PaginatedResponse, InventoryFilters as IFilters,
} from "@/types/inventory";

const DEFAULT_FILTERS: IFilters = {
  page: 1,
  page_size: 15,
  sort_by: "product_name",
  sort_order: "asc",
};

export default function InventoryPage() {
  // ── Stats ────────────────────────────────────────────────────────────────
  const [inventoryStats, setInventoryStats] = useState<InventoryStats | null>(null);
  const [dealerStats, setDealerStats] = useState<DealerStats | null>(null);
  const [statsLoading, setStatsLoading] = useState(true);

  // ── Table data ───────────────────────────────────────────────────────────
  const [data, setData] = useState<PaginatedResponse<InventoryItem> | null>(null);
  const [tableLoading, setTableLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // ── Filters ──────────────────────────────────────────────────────────────
  const [filters, setFilters] = useState<IFilters>(DEFAULT_FILTERS);
  const [categories, setCategories] = useState<string[]>([]);
  const [dealers, setDealers] = useState<DealerProfile[]>([]);

  // ── Drawer ───────────────────────────────────────────────────────────────
  const [selectedItem, setSelectedItem] = useState<InventoryItem | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  // ── Load stats ────────────────────────────────────────────────────────────
  const loadStats = useCallback(async () => {
    try {
      const [inv, deal] = await Promise.all([
        inventoryService.getStats(),
        dealerService.getStats(),
      ]);
      setInventoryStats(inv);
      setDealerStats(deal);
    } catch {
      // Stats failure is non-fatal
    } finally {
      setStatsLoading(false);
    }
  }, []);

  // ── Load inventory data ──────────────────────────────────────────────────
  const loadInventory = useCallback(async (f: IFilters) => {
    setTableLoading(true);
    setError(null);
    try {
      const result = await inventoryService.getInventory(f);
      setData(result);
    } catch (e: any) {
      setError(e?.message ?? "Failed to load inventory. Is the backend running?");
    } finally {
      setTableLoading(false);
    }
  }, []);

  // ── Load filter options ──────────────────────────────────────────────────
  const loadFilterOptions = useCallback(async () => {
    try {
      const [cats, deal] = await Promise.all([
        inventoryService.getCategories(),
        dealerService.getDealers(),
      ]);
      setCategories(cats);
      setDealers(deal);
    } catch {}
  }, []);

  // ── Initial load ─────────────────────────────────────────────────────────
  useEffect(() => {
    loadStats();
    loadFilterOptions();
  }, []);

  useEffect(() => {
    loadInventory(filters);
  }, [filters]);

  // ── Handlers ─────────────────────────────────────────────────────────────
  const handleFilterChange = (partial: Partial<IFilters>) => {
    setFilters((prev) => ({ ...prev, ...partial }));
  };

  const handleSort = (col: string) => {
    setFilters((prev) => ({
      ...prev,
      sort_by: col,
      sort_order: prev.sort_by === col && prev.sort_order === "asc" ? "desc" : "asc",
      page: 1,
    }));
  };

  const handleRowClick = (item: InventoryItem) => {
    setSelectedItem(item);
    setDrawerOpen(true);
  };

  const handleRefresh = () => {
    loadStats();
    loadInventory(filters);
  };

  return (
    <>
      <PageHeader
        title="Inventory"
        description="Real-time stock tracking, reorder alerts, and dealer management. Click any product to view full details."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Inventory" }]}
        actions={
          <div className="flex items-center gap-2">
            <button
              onClick={handleRefresh}
              className="flex items-center gap-2 px-3 h-9 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${tableLoading ? "animate-spin" : ""}`} />
              Refresh
            </button>
            <button className="flex items-center gap-2 px-3 h-9 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all">
              <Download className="w-3.5 h-3.5" />
              Export
            </button>
          </div>
        }
      />

      {/* Stats */}
      <InventoryStatsBar
        inventoryStats={inventoryStats}
        dealerStats={dealerStats}
        loading={statsLoading}
      />

      {/* Error Banner */}
      {error && (
        <div className="mb-4 p-4 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-400 text-sm flex items-center gap-3">
          <span className="flex-1">{error}</span>
          <button
            onClick={() => setError(null)}
            className="text-rose-400/60 hover:text-rose-400"
          >
            ✕
          </button>
        </div>
      )}

      {/* Filters */}
      <InventoryFilters
        filters={filters}
        categories={categories}
        dealers={dealers}
        onChange={handleFilterChange}
        onReset={() => setFilters(DEFAULT_FILTERS)}
      />

      {/* Table */}
      <InventoryTable
        items={data?.items ?? []}
        total={data?.total ?? 0}
        page={data?.page ?? 1}
        pageSize={data?.page_size ?? 15}
        totalPages={data?.total_pages ?? 1}
        loading={tableLoading}
        filters={filters}
        onSort={handleSort}
        onPageChange={(p) => handleFilterChange({ page: p })}
        onRowClick={handleRowClick}
      />

      {/* Product Detail Drawer */}
      <ProductDrawer
        item={selectedItem}
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />
    </>
  );
}
