import { api } from "@/lib/api";

export interface MemoryPatternItem {
  workflow_log_id: number;
  workflow_name: string;
  status: string;
  trigger_type: string;
  similarity_score: number;
  execution_count: number;
  successful_executions: number;
  failed_executions: number;
  average_execution_time_ms: number;
  approval_auto_count: number;
  approval_manual_count: number;
  inventory_shortage_count: number;
  supplier_delay_count: number;
  customer_request_count: number;
  common_agents: string[];
  lessons: string[];
  recommended_actions: string[];
  last_seen: string;
}

export interface MemoryLessonItem {
  category: string;
  title: string;
  lesson: string;
  evidence_count: number;
  confidence: number;
  examples: string[];
}

export interface MemoryRecommendationItem {
  title: string;
  recommendation: string;
  rationale: string;
  priority: "high" | "medium" | "low" | string;
  confidence: number;
  source_pattern: string;
}

export interface MemoryWorkflowsResponse {
  items: MemoryPatternItem[];
  total: number;
  current_workflow: MemoryPatternItem | null;
  frequent_failures: MemoryPatternItem[];
  frequent_successes: MemoryPatternItem[];
  confidence_improvement: number;
  retrained_at: string | null;
}

export interface MemoryLessonsResponse {
  items: MemoryLessonItem[];
  total: number;
}

export interface MemoryRecommendationsResponse {
  items: MemoryRecommendationItem[];
  total: number;
  confidence_improvement: number;
}

export interface MemoryRetrainResponse {
  retrained: boolean;
  snapshot_id: number | null;
  workflow_log_id: number | null;
  confidence_improvement: number;
  workflows: MemoryPatternItem[];
  lessons: MemoryLessonItem[];
  recommendations: MemoryRecommendationItem[];
  message: string;
}

export const memoryService = {
  async getWorkflows(limit = 10): Promise<MemoryWorkflowsResponse> {
    return api.get<MemoryWorkflowsResponse>(`/memory/workflows?limit=${limit}`);
  },

  async getLessons(limit = 10): Promise<MemoryLessonsResponse> {
    return api.get<MemoryLessonsResponse>(`/memory/lessons?limit=${limit}`);
  },

  async getRecommendations(limit = 10): Promise<MemoryRecommendationsResponse> {
    return api.get<MemoryRecommendationsResponse>(`/memory/recommendations?limit=${limit}`);
  },

  async retrain(payload: {
    workflow_log_id?: number;
    range_days?: number;
    limit?: number;
    retrain?: boolean;
  } = {}): Promise<MemoryRetrainResponse> {
    return api.post<MemoryRetrainResponse>("/memory/retrain", {
      range_days: payload.range_days ?? 90,
      limit: payload.limit ?? 10,
      workflow_log_id: payload.workflow_log_id,
      retrain: payload.retrain ?? true,
    });
  },
};
