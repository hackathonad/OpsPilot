import { api } from "@/lib/api";
import type {
  InventoryItem,
  InventoryStats,
  InventoryHistoryRecord,
  PaginatedResponse,
  InventoryFilters,
} from "@/types/inventory";

export const inventoryService = {
  /**
   * Fetch paginated inventory with search, filter, sort support.
   */
  async getInventory(
    filters: InventoryFilters = {}
  ): Promise<PaginatedResponse<InventoryItem>> {
    const params = new URLSearchParams();
    if (filters.page) params.set("page", String(filters.page));
    if (filters.page_size) params.set("page_size", String(filters.page_size));
    if (filters.search) params.set("search", filters.search);
    if (filters.category) params.set("category", filters.category);
    if (filters.dealer_id) params.set("dealer_id", String(filters.dealer_id));
    if (filters.status) params.set("status", filters.status);
    if (filters.needs_reorder !== undefined)
      params.set("needs_reorder", String(filters.needs_reorder));
    if (filters.sort_by) params.set("sort_by", filters.sort_by);
    if (filters.sort_order) params.set("sort_order", filters.sort_order);
    const qs = params.toString();
    return api.get<PaginatedResponse<InventoryItem>>(
      `/inventory/${qs ? `?${qs}` : ""}`
    );
  },

  /**
   * Fetch a single inventory item with dealer information.
   */
  async getInventoryById(id: number): Promise<InventoryItem> {
    return api.get<InventoryItem>(`/inventory/${id}`);
  },

  /**
   * Fetch aggregate stats (totals, stock counts, value).
   */
  async getStats(): Promise<InventoryStats> {
    return api.get<InventoryStats>("/inventory/stats");
  },

  /**
   * Fetch stock change history for a specific inventory item.
   */
  async getHistory(
    inventoryId: number,
    limit = 50
  ): Promise<InventoryHistoryRecord[]> {
    return api.get<InventoryHistoryRecord[]>(
      `/inventory/${inventoryId}/history?limit=${limit}`
    );
  },

  /**
   * Fetch distinct categories for filter dropdown.
   */
  async getCategories(): Promise<string[]> {
    return api.get<string[]>("/inventory/categories");
  },
};
