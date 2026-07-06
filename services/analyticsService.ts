/**
 * analyticsService.ts
 *
 * Provides analytics metrics and time-series data from the FastAPI backend.
 * Calls /api/v1/analytics endpoints to retrieve operations KPIs, supplier performance,
 * inventory insights, and AI recommendations.
 */

import { api } from "@/lib/api";

export interface WorkflowKPIs {
  total_workflows: number;
  completed_workflows: number;
  failed_workflows: number;
  running_workflows: number;
  completion_rate: number;
  avg_completion_time_ms: number;
  total_executions: number;
  success_rate: number;
  total_tokens_used: number;
}

export interface SupplierScorecardItem {
  supplier_id: number;
  supplier_name: string;
  dealer_code: string;
  contact_email: string | null;
  city: string | null;
  reliability_score: number;
  avg_lead_time_days: number;
  total_pos: number;
  total_spend: number;
  delayed_pos_count: number;
  performance_rank: number;
}

export interface InventoryInsightItem {
  sku: string;
  product_name: string;
  category: string | null;
  available_stock: number;
  quantity_on_hand: number;
  quantity_reserved: number;
  reorder_threshold: number;
  needs_reorder: boolean;
  predicted_shortage: boolean;
  recommended_reorder_qty: number;
}

export interface AnalyticsDashboardData {
  operational_health_score: number;
  kpis: WorkflowKPIs;
  supplier_scorecard: SupplierScorecardItem[];
  inventory_insights: InventoryInsightItem[];
  executive_summary: string;
  recommendations: string[];
}

export const analyticsService = {
  /**
   * Fetch the full operations executive analytics dashboard bundle.
   */
  async getDashboardData(): Promise<AnalyticsDashboardData> {
    return api.get<AnalyticsDashboardData>("/analytics/dashboard");
  },

  /**
   * Fetch only the AI executive summary.
   */
  async getExecutiveSummary(): Promise<{ executive_summary: string }> {
    return api.get<{ executive_summary: string }>("/analytics/summary");
  },

  /**
   * Fetch supplier scorecard metrics.
   */
  async getSupplierPerformance(): Promise<SupplierScorecardItem[]> {
    return api.get<SupplierScorecardItem[]>("/analytics/supplier-performance");
  },

  /**
   * Fetch inventory shortage predictions and insights.
   */
  async getInventoryInsights(): Promise<InventoryInsightItem[]> {
    return api.get<InventoryInsightItem[]>("/analytics/inventory-insights");
  },

  /**
   * Fetch AI recommendations for operations.
   */
  async getRecommendations(): Promise<{ recommendations: string[] }> {
    return api.get<{ recommendations: string[] }>("/analytics/recommendations");
  },
};
