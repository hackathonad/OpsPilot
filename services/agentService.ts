import { api } from "@/lib/api";
import type {
  AgentInfo,
  AgentRunRequest,
  AgentRunResponse,
  AgentExecutionRecord,
  PaginatedExecutions,
  AgentStats,
} from "@/types/agent";

export const agentService = {
  /**
   * List all registered agents with their metadata.
   */
  async listAgents(): Promise<AgentInfo[]> {
    return api.get<AgentInfo[]>("/agents/");
  },

  /**
   * Run the Customer Intelligence Agent on a raw email payload.
   */
  async runCustomerIntelligenceAgent(
    payload: AgentRunRequest
  ): Promise<AgentRunResponse> {
    return api.post<AgentRunResponse>(
      "/agents/customer-intelligence/run",
      payload
    );
  },

  /**
   * List all past agent executions with optional filtering.
   */
  async getExecutions(
    page = 1,
    pageSize = 20,
    agentType?: string
  ): Promise<PaginatedExecutions> {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (agentType) params.set("agent_type", agentType);
    return api.get<PaginatedExecutions>(`/agents/executions?${params}`);
  },

  /**
   * Get a single execution record by ID.
   */
  async getExecution(id: number): Promise<AgentExecutionRecord> {
    return api.get<AgentExecutionRecord>(`/agents/executions/${id}`);
  },

  /**
   * Get aggregate stats (optionally filtered by agent_type).
   */
  async getStats(agentType?: string): Promise<AgentStats> {
    const qs = agentType ? `?agent_type=${agentType}` : "";
    return api.get<AgentStats>(`/agents/stats${qs}`);
  },
};
