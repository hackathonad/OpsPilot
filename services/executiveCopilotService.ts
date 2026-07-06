import { api } from "@/lib/api";

export interface CopilotSource {
  source_type: string;
  source_id: number | null;
  title: string;
  summary: string;
  metadata: Record<string, unknown>;
}

export interface CopilotSuggestion {
  question: string;
  category: string;
  description: string;
}

export interface CopilotChatRequest {
  question: string;
  conversation_id?: string;
  limit?: number;
}

export interface CopilotChatResponse {
  conversation_id: string;
  question: string;
  answer: string;
  confidence: number;
  intent: string;
  sources: CopilotSource[];
  suggestions: CopilotSuggestion[];
  summary: Record<string, unknown>;
  timestamp: string;
}

export interface CopilotHistoryTurn {
  execution_id: number;
  question: string;
  answer: string;
  confidence: number;
  sources: CopilotSource[];
  created_at: string;
  intent: string;
}

export interface CopilotHistoryResponse {
  items: CopilotHistoryTurn[];
  total: number;
}

export const executiveCopilotService = {
  async chat(payload: CopilotChatRequest): Promise<CopilotChatResponse> {
    return api.post<CopilotChatResponse>("/copilot/chat", payload);
  },

  async getHistory(limit = 10): Promise<CopilotHistoryResponse> {
    return api.get<CopilotHistoryResponse>(`/copilot/history?limit=${limit}`);
  },

  async getSuggestions(): Promise<CopilotSuggestion[]> {
    return api.get<CopilotSuggestion[]>("/copilot/suggestions");
  },
};
