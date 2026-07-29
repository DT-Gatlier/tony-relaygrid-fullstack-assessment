// These types mirror the backend's Pydantic schemas (app/schemas/*.py)
// field-for-field. If the backend's response shape changes, this file is
// the first place to update - see docs/frontend-handover.md for the
// process we use to keep these in sync.

export type UserRole = "MEMBER" | "ORG_ADMIN" | "PLATFORM_ADMIN";

export type ParcelStatus =
  | "CREATED"
  | "IN_TRANSIT"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "EXCEPTION";

export type EventType =
  | "created"
  | "picked_up"
  | "in_transit"
  | "arrived_at_hub"
  | "out_for_delivery"
  | "delivered"
  | "delivery_failed"
  | "returned"
  | "exception";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: "bearer";
  role: UserRole;
  organization_id: string;
}

export interface Parcel {
  id: string;
  tracking_code: string;
  status: ParcelStatus;
  description: string | null;
  created_at: string; // ISO 8601 UTC, as returned by the API - never reformatted before storage
}

export interface ParcelEvent {
  id: string;
  event_type: EventType;
  occurred_at: string; // ISO 8601 UTC
  location_code: string | null;
  event_metadata: Record<string, unknown>;
}

export interface ParcelDetail extends Parcel {
  events: ParcelEvent[];
}

export interface ParcelListResponse {
  items: Parcel[];
  total: number;
  page: number;
  page_size: number;
}

export interface ParcelCreateRequest {
  tracking_code: string;
  description?: string | null;
}

export interface IngestEventRequest {
  event_id: string;
  event_type: EventType;
  occurred_at: string;
  location_code?: string | null;
  metadata?: Record<string, unknown>;
}

export interface IngestEventResponse {
  submission_id: string;
  outcome: "accepted" | "duplicate";
  parcel_event_id: string;
  event_type: EventType;
  occurred_at: string;
  location_code: string | null;
}

// A normalized shape every failed API call resolves to, regardless of
// whether it was a network failure, a validation error, or a structured
// error from the backend. Every UI component that calls the API only
// ever has to handle ONE error shape.
export interface ApiError {
  status: number; // 0 for network-level failures (no response at all)
  code: string; // machine-readable, e.g. "invalid_api_key", "not_found", "network_error"
  message: string; // human-readable, safe to show directly in the UI
}
