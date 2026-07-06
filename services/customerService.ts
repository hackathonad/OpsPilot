import { api } from "@/lib/api";

export interface CustomerEmailRecord {
  id: number;
  sender: string;
  recipient: string;
  subject: string | null;
  body: string | null;
  received_at: string | null;
  status: "unread" | "read" | "processed";
  priority: "low" | "medium" | "high" | "urgent";
  created_at: string;
}

export const customerService = {
  /**
   * Fetch all customer emails from the backend.
   */
  async getInboxMessages(skip = 0, limit = 50): Promise<CustomerEmailRecord[]> {
    return api.get<CustomerEmailRecord[]>(`/customer-emails/?skip=${skip}&limit=${limit}`);
  },

  /**
   * Fetch a single customer email by ID.
   */
  async getInboxMessage(id: number): Promise<CustomerEmailRecord> {
    return api.get<CustomerEmailRecord>(`/customer-emails/${id}`);
  },

  /**
   * Update message status (e.g. read/processed).
   */
  async updateMessageStatus(id: number, status: string): Promise<CustomerEmailRecord> {
    return api.put<CustomerEmailRecord>(`/customer-emails/${id}`, { status });
  },
};
