import { api } from "@/lib/api";

export interface PendingPOItem {
  product_name: string;
  sku: string;
  quantity: number;
  unit_price: number;
  total_price: number;
}

export interface PendingPurchaseOrder {
  id: number;
  po_number: string;
  supplier_name: string;
  supplier_email: string;
  total_amount: number;
  priority: "low" | "medium" | "high" | "urgent";
  status: string;
  created_at: string;
  expected_delivery: string | null;
  drafted_email: string | null;
  items: PendingPOItem[];
}

export const purchaseOrderService = {
  /**
   * Fetch all purchase orders awaiting owner approval.
   */
  async getPendingApprovals(): Promise<PendingPurchaseOrder[]> {
    return api.get<PendingPurchaseOrder[]>("/purchase-orders/pending");
  },

  /**
   * Approve a pending purchase order.
   */
  async approvePurchaseOrder(
    id: number,
    comments?: string
  ): Promise<{ success: boolean; message: string }> {
    return api.post<{ success: boolean; message: string }>(
      `/purchase-orders/${id}/approve`,
      { comments }
    );
  },

  /**
   * Reject a pending purchase order.
   */
  async rejectPurchaseOrder(
    id: number,
    comments?: string
  ): Promise<{ success: boolean; message: string }> {
    return api.post<{ success: boolean; message: string }>(
      `/purchase-orders/${id}/reject`,
      { comments }
    );
  },
  /**
   * Fetch all purchase orders.
   */
  async getPurchaseOrders(skip = 0, limit = 50): Promise<any[]> {
    return api.get<any[]>(`/purchase-orders/?skip=${skip}&limit=${limit}`);
  },
};
