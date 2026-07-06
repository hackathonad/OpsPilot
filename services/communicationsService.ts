import { api } from "@/lib/api";

export interface EmailHistoryRecord {
  id: number;
  customer_response_id: number | null;
  to_address: string;
  from_address: string;
  subject: string;
  provider: string;
  delivery_status: string;
  response_time_ms: number | null;
  error_message: string | null;
  created_at: string;
}

export interface CustomerResponseRecord {
  id: number;
  workflow_log_id: number | null;
  customer_email: string;
  customer_name: string | null;
  situation: string;
  subject: string;
  body: string;
  product: string | null;
  quantity: number | null;
  available_quantity: number | null;
  expected_delivery: string | null;
  status: "pending" | "sent" | "failed";
  sent_at: string | null;
  created_at: string;
  email_history?: EmailHistoryRecord[];
}

export interface CommunicationsStats {
  total_responses: number;
  sent_count: number;
  failed_count: number;
  pending_count: number;
  avg_response_time_ms: number;
  by_situation: Record<string, number>;
  by_provider: Record<string, number>;
}

export const communicationsService = {
  /**
   * Fetch all customer responses with optional filtering.
   */
  async getCustomerResponses(filters?: {
    situation?: string;
    status?: string;
  }): Promise<CustomerResponseRecord[]> {
    const params: Record<string, string> = {};
    if (filters?.situation) params.situation = filters.situation;
    if (filters?.status) params.status = filters.status;
    const query = new URLSearchParams(params).toString();
    const url = `/customer-responses/${query ? `?${query}` : ""}`;
    return api.get<CustomerResponseRecord[]>(url);
  },

  /**
   * Fetch aggregate metrics/stats for dashboard.
   */
  async getStats(): Promise<CommunicationsStats> {
    return api.get<CommunicationsStats>("/customer-responses/stats");
  },

  /**
   * Fetch single customer response detail.
   */
  async getCustomerResponse(id: number): Promise<CustomerResponseRecord> {
    return api.get<CustomerResponseRecord>(`/customer-responses/${id}`);
  },

  /**
   * Fetch full email audit history.
   */
  async getEmailHistory(): Promise<EmailHistoryRecord[]> {
    return api.get<EmailHistoryRecord[]>("/customer-responses/history/all");
  },
};
