// ============================================================
// OpsPilot AI — Shared Type Definitions
// ============================================================

// --------------- Generic API Response ---------------
export interface ApiResponse<T = unknown> {
  data: T;
  message: string;
  success: boolean;
  error?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

// --------------- Navigation ---------------
export interface NavItem {
  label: string;
  href: string;
  icon: string;
  badge?: number;
}

// --------------- User / Auth ---------------
export interface User {
  id: string;
  name: string;
  email: string;
  avatarUrl?: string;
  role: UserRole;
  organizationId: string;
  createdAt: string;
  updatedAt: string;
}

export type UserRole = "admin" | "manager" | "operator" | "viewer";

// --------------- Organization ---------------
export interface Organization {
  id: string;
  name: string;
  slug: string;
  logoUrl?: string;
  plan: PlanType;
  createdAt: string;
}

export type PlanType = "free" | "starter" | "professional" | "enterprise";

// --------------- Status Types ---------------
export type StatusVariant =
  | "active"
  | "inactive"
  | "pending"
  | "processing"
  | "completed"
  | "failed"
  | "warning"
  | "info";

// --------------- Customer / Inbox ---------------
export interface Customer {
  id: string;
  name: string;
  email: string;
  phone?: string;
  status: StatusVariant;
  createdAt: string;
  updatedAt: string;
}

export interface InboxMessage {
  id: string;
  customerId: string;
  customerName: string;
  subject: string;
  preview: string;
  status: "open" | "pending" | "resolved";
  priority: "low" | "medium" | "high" | "urgent";
  createdAt: string;
  updatedAt: string;
}

// --------------- Inventory ---------------
export interface InventoryItem {
  id: string;
  sku: string;
  name: string;
  category: string;
  quantity: number;
  unit: string;
  unitPrice: number;
  reorderPoint: number;
  supplierId: string;
  status: "in_stock" | "low_stock" | "out_of_stock" | "discontinued";
  createdAt: string;
  updatedAt: string;
}

// --------------- Procurement ---------------
export interface ProcurementOrder {
  id: string;
  supplierId: string;
  supplierName: string;
  items: ProcurementOrderItem[];
  totalAmount: number;
  status: "draft" | "sent" | "confirmed" | "delivered" | "cancelled";
  expectedDelivery?: string;
  createdAt: string;
  updatedAt: string;
}

export interface ProcurementOrderItem {
  inventoryItemId: string;
  itemName: string;
  quantity: number;
  unitPrice: number;
  totalPrice: number;
}

// --------------- Supplier ---------------
export interface Supplier {
  id: string;
  name: string;
  email: string;
  phone?: string;
  address?: string;
  category: string;
  status: StatusVariant;
  rating?: number;
  createdAt: string;
  updatedAt: string;
}

// --------------- Analytics ---------------
export interface AnalyticsMetric {
  label: string;
  value: number | string;
  change?: number;
  changeType?: "increase" | "decrease" | "neutral";
  unit?: string;
}

export interface TimeSeriesDataPoint {
  timestamp: string;
  value: number;
  label?: string;
}

// --------------- Workflow ---------------
export interface Workflow {
  id: string;
  name: string;
  description: string;
  status: "active" | "paused" | "failed" | "draft";
  triggeredBy: string;
  lastRunAt?: string;
  nextRunAt?: string;
  runCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface WorkflowRun {
  id: string;
  workflowId: string;
  status: "running" | "completed" | "failed" | "cancelled";
  startedAt: string;
  completedAt?: string;
  logs: string[];
}

// --------------- AI Agent ---------------
export interface AIAgent {
  id: string;
  name: string;
  description: string;
  type: AgentType;
  status: "online" | "offline" | "busy" | "error";
  model: string;
  tasksCompleted: number;
  lastActiveAt?: string;
  createdAt: string;
}

export type AgentType =
  | "customer_support"
  | "inventory_monitor"
  | "procurement_assistant"
  | "analytics_reporter"
  | "workflow_orchestrator"
  | "general";

// --------------- Notification ---------------
export interface Notification {
  id: string;
  title: string;
  message: string;
  type: "info" | "success" | "warning" | "error";
  read: boolean;
  createdAt: string;
}

// --------------- UI Helpers ---------------
export interface BreadcrumbItem {
  label: string;
  href?: string;
}

export interface SelectOption {
  label: string;
  value: string;
  disabled?: boolean;
}

export interface TableColumn<T = Record<string, unknown>> {
  key: keyof T | string;
  label: string;
  sortable?: boolean;
  width?: string;
  align?: "left" | "center" | "right";
}

export interface StatCardData {
  title: string;
  value: string | number;
  description?: string;
  icon?: string;
  trend?: {
    value: number;
    direction: "up" | "down" | "neutral";
  };
}
