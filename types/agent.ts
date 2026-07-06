// TypeScript interfaces for the AI Agent system
// Mirrors the backend Pydantic schemas exactly

export type AgentStatus = "active" | "idle" | "running" | "error" | "offline";
export type ExecutionStatus = "started" | "completed" | "failed";

export interface AgentInfo {
  name: string;
  role: string;
  description: string;
  agent_type: string;
  version: string;
  next_agent: string | null;
  supported_intents: string[];
  status: AgentStatus;
}

export interface AgentRunRequest {
  body: string;
  sender_name?: string;
  sender_email?: string;
  subject?: string;
  email_id?: number;
}

export interface EmailAnalysisOutput {
  customer_name: string;
  email: string;
  subject: string | null;
  intent: string;
  priority: "low" | "medium" | "high" | "urgent";
  products: string[];
  quantities: number[];
  confidence: number;
  summary: string;
  next_agent: string;
  sentiment: "positive" | "neutral" | "negative" | null;
  language: string | null;
}

export interface AgentRunResponse {
  execution_id: number | null;
  agent_name: string;
  success: boolean;
  confidence: number;
  next_agent: string | null;
  execution_time_ms: number;
  tokens_used: number;
  llm_provider: string | null;
  model_used: string | null;
  data: EmailAnalysisOutput & { raw_llm_response?: string };
  error: string | null;
}

export interface AgentExecutionRecord {
  id: number;
  agent_name: string;
  agent_type: string;
  status: ExecutionStatus;
  success: boolean;
  confidence_score: number | null;
  next_agent: string | null;
  execution_time_ms: number | null;
  tokens_used: number;
  llm_provider: string | null;
  model_used: string | null;
  error_message: string | null;
  input_data: Record<string, unknown> | null;
  output_data: Record<string, unknown> | null;
  created_at: string;
}

export interface PaginatedExecutions {
  items: AgentExecutionRecord[];
  total: number;
  page: number;
  page_size: number;
}

export interface AgentStats {
  total_executions: number;
  successful_executions: number;
  failed_executions: number;
  success_rate: number;
  avg_confidence: number;
  avg_execution_time_ms: number;
  total_tokens_used: number;
  executions_today: number;
}
