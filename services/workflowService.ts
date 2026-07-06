import { api } from "@/lib/api";

export interface WorkflowLogMessage {
  timestamp: string;
  event: string;
  message: string;
}

export interface WorkflowAgentExecution {
  id: number;
  agent_name: string;
  agent_type: string;
  status: string;
  success: boolean;
  confidence_score: number | null;
  next_agent: string | null;
  execution_time_ms: number | null;
  tokens_used: number;
  output_data: any;
  created_at: string;
}

export interface WorkflowRunRecord {
  id: number;
  workflow_name: string;
  status: "running" | "completed" | "failed";
  started_at: string;
  completed_at: string | null;
  trigger_type: string;
  customer_email_id: number | null;
  logs: WorkflowLogMessage[] | null;
  agent_executions: WorkflowAgentExecution[];
}

export interface MonitorAgentExecutionStep {
  step: number;
  agent_type: string;
  agent_name: string;
  status: "pending" | "running" | "completed" | "failed" | "skipped";
  success: boolean | null;
  execution_time_ms: number | null;
  tokens_used: number | null;
  started_at: string | null;
  error: string | null;
}

export interface WorkflowMonitorRecord {
  workflow_id: number;
  workflow_name: string;
  current_state: string;
  current_agent: string | null;
  elapsed_time_ms: number;
  started_at: string | null;
  completed_at: string | null;
  retry_count: number;
  failure_count: number;
  execution_chain: MonitorAgentExecutionStep[];
  event_log: WorkflowLogMessage[];
  failures: any[];
}

export interface SupervisorDashboardStats {
  workforce: {
    total_agents: number;
    active_agents: number;
    agent_names: string[];
  };
  workflows: {
    running: number;
    completed_today: number;
    failed_today: number;
    total_all_time: number;
    completion_rate: number;
    failure_rate: number;
  };
  performance: {
    avg_execution_time_ms: number;
    avg_tokens_per_workflow: number;
    total_tokens_used: number;
  };
  agent_health: {
    agent_type: string;
    agent_name: string;
    total_executions: number;
    successful_executions: number;
    failed_executions: number;
    success_rate: number;
    avg_execution_time_ms: number;
  }[];
}

export const workflowService = {
  /**
   * Fetch all workflow runs history from the backend.
   */
  async getWorkflowRuns(): Promise<WorkflowRunRecord[]> {
    return api.get<WorkflowRunRecord[]>("/workflows/");
  },

  /**
   * Fetch a single workflow run detail with its execution timeline by ID.
   */
  async getWorkflowRun(id: number): Promise<WorkflowRunRecord> {
    return api.get<WorkflowRunRecord>(`/workflows/${id}`);
  },

  /**
   * Trigger the multi-agent order fulfillment workflow.
   */
  async runWorkflow(payload: {
    body: string;
    sender_name?: string;
    sender_email?: string;
    subject?: string;
  }): Promise<{ status: string; workflow_log_id: number; error?: string }> {
    return api.post<{ status: string; workflow_log_id: number; error?: string }>(
      "/workflows/run",
      payload
    );
  },

  /**
   * Fetch all workflow monitors (timeline views).
   */
  async getMonitorRuns(skip = 0, limit = 20): Promise<WorkflowMonitorRecord[]> {
    return api.get<WorkflowMonitorRecord[]>(`/supervisor/monitor?skip=${skip}&limit=${limit}`);
  },

  /**
   * Fetch a single workflow monitor by ID.
   */
  async getMonitorRun(id: number): Promise<WorkflowMonitorRecord> {
    return api.get<WorkflowMonitorRecord>(`/supervisor/monitor/${id}`);
  },

  /**
   * Fetch supervisor dashboard stats.
   */
  async getDashboardStats(): Promise<SupervisorDashboardStats> {
    return api.get<SupervisorDashboardStats>("/supervisor/dashboard");
  },

  /**
   * Fetch agent health status.
   */
  async getAgentHealth(): Promise<any[]> {
    return api.get<any[]>("/supervisor/agent-health");
  },
};

