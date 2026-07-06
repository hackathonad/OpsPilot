import { api } from "@/lib/api";
import type { DealerProfile, DealerWithInventory, DealerStats } from "@/types/inventory";

export const dealerService = {
  /**
   * Fetch all dealers.
   */
  async getDealers(): Promise<DealerProfile[]> {
    return api.get<DealerProfile[]>("/dealers/");
  },

  /**
   * Fetch a single dealer with their full inventory list.
   */
  async getDealerById(id: number): Promise<DealerWithInventory> {
    return api.get<DealerWithInventory>(`/dealers/${id}`);
  },

  /**
   * Fetch aggregate dealer statistics.
   */
  async getStats(): Promise<DealerStats> {
    return api.get<DealerStats>("/dealers/stats");
  },

  /**
   * Fetch all inventory products supplied by a specific dealer.
   */
  async getDealerInventory(id: number): Promise<DealerWithInventory> {
    return api.get<DealerWithInventory>(`/dealers/${id}/inventory`);
  },
};
