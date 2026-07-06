/**
 * supplierService.ts
 *
 * Manages supplier records and procurement orders via the FastAPI backend.
 * TODO: Connect to /api/v1/suppliers and /api/v1/procurement endpoints
 */

import type {
  ApiResponse,
  PaginatedResponse,
  Supplier,
  ProcurementOrder,
  ProcurementOrderItem,
} from "@/types";

export interface SupplierFilters {
  status?: Supplier["status"];
  category?: string;
  search?: string;
  page?: number;
  pageSize?: number;
}

export interface CreateSupplierPayload {
  name: string;
  email: string;
  phone?: string;
  address?: string;
  category: string;
}

export interface CreateProcurementOrderPayload {
  supplierId: string;
  items: Omit<ProcurementOrderItem, "totalPrice">[];
  expectedDelivery?: string;
}

/**
 * Fetch all suppliers (paginated).
 * TODO: GET /api/v1/suppliers
 */
export async function getSuppliers(
  _filters?: SupplierFilters
): Promise<ApiResponse<PaginatedResponse<Supplier>>> {
  // TODO: Implement
  throw new Error("supplierService.getSuppliers: not implemented");
}

/**
 * Fetch a single supplier by ID.
 * TODO: GET /api/v1/suppliers/:id
 */
export async function getSupplier(
  _id: string
): Promise<ApiResponse<Supplier>> {
  // TODO: Implement
  throw new Error("supplierService.getSupplier: not implemented");
}

/**
 * Create a new supplier.
 * TODO: POST /api/v1/suppliers
 */
export async function createSupplier(
  _payload: CreateSupplierPayload
): Promise<ApiResponse<Supplier>> {
  // TODO: Implement
  throw new Error("supplierService.createSupplier: not implemented");
}

/**
 * Update a supplier record.
 * TODO: PATCH /api/v1/suppliers/:id
 */
export async function updateSupplier(
  _id: string,
  _payload: Partial<CreateSupplierPayload>
): Promise<ApiResponse<Supplier>> {
  // TODO: Implement
  throw new Error("supplierService.updateSupplier: not implemented");
}

/**
 * Create a procurement order for a supplier.
 * TODO: POST /api/v1/procurement
 */
export async function createProcurementOrder(
  _payload: CreateProcurementOrderPayload
): Promise<ApiResponse<ProcurementOrder>> {
  // TODO: Implement — may also trigger n8n workflow
  throw new Error("supplierService.createProcurementOrder: not implemented");
}

/**
 * Fetch all procurement orders (paginated).
 * TODO: GET /api/v1/procurement
 */
export async function getProcurementOrders(
  _supplierId?: string
): Promise<ApiResponse<PaginatedResponse<ProcurementOrder>>> {
  // TODO: Implement
  throw new Error("supplierService.getProcurementOrders: not implemented");
}
