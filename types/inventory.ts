// TypeScript interfaces mirroring the backend Pydantic schemas exactly.
// These are the single source of truth for frontend data shapes.

export type StockStatus = "healthy" | "low_stock" | "critical" | "out_of_stock";

export interface DealerSummary {
  id: number;
  dealer_code: string;
  name: string;
  city: string | null;
  avg_lead_time_days: number | null;
  payment_terms: string | null;
  reliability_score: number | null;
  contact_email: string | null;
}

export interface DealerProfile extends DealerSummary {
  phone: string | null;
  address: string | null;
  products_supplied: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface DealerWithInventory extends DealerProfile {
  inventory_items: InventorySummary[];
}

export interface DealerStats {
  total_dealers: number;
  active_dealers: number;
  avg_reliability_score: number;
  avg_lead_time_days: number;
}

export interface InventorySummary {
  id: number;
  product_id: string;
  product_name: string;
  sku: string;
  category: string | null;
  available_stock: number;
  status: StockStatus;
  unit_price: number;
}

export interface InventoryItem {
  id: number;
  product_id: string;
  product_name: string;
  sku: string;
  category: string | null;
  quantity_on_hand: number;
  quantity_reserved: number;
  available_stock: number;
  reorder_threshold: number;
  needs_reorder: boolean;
  unit: string;
  unit_price: number;
  primary_dealer_id: number | null;
  last_restocked_date: string | null;
  status: StockStatus;
  created_at: string;
  updated_at: string;
  dealer: DealerSummary | null;
}

export interface InventoryStats {
  total_products: number;
  healthy_count: number;
  low_stock_count: number;
  critical_count: number;
  out_of_stock_count: number;
  needs_reorder_count: number;
  total_inventory_value: number;
  recently_restocked: number;
}

export interface InventoryHistoryRecord {
  id: number;
  inventory_id: number;
  change_type: string;
  old_quantity: number;
  new_quantity: number;
  quantity_delta: number;
  changed_by: string | null;
  notes: string | null;
  reference_id: string | null;
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface InventoryFilters {
  search?: string;
  category?: string;
  dealer_id?: number;
  status?: StockStatus | "";
  needs_reorder?: boolean;
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: "asc" | "desc";
}
