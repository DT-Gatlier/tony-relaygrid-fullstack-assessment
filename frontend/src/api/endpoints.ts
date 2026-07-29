import { apiRequest } from "./client";
import type {
  IngestEventRequest,
  IngestEventResponse,
  LoginRequest,
  LoginResponse,
  Parcel,
  ParcelCreateRequest,
  ParcelDetail,
  ParcelListResponse,
} from "./types";

export function login(body: LoginRequest, signal?: AbortSignal): Promise<LoginResponse> {
  return apiRequest<LoginResponse>("/api/auth/login", { method: "POST", body, signal });
}

export interface ListParcelsParams {
  tracking_code?: string;
  status?: string;
  page?: number;
  page_size?: number;
  [key: string]: string | number | undefined;
}

export function listParcels(
  params: ListParcelsParams,
  signal?: AbortSignal
): Promise<ParcelListResponse> {
  return apiRequest<ParcelListResponse>("/api/parcels", { query: params, signal });
}

export function getParcel(trackingCode: string, signal?: AbortSignal): Promise<ParcelDetail> {
  return apiRequest<ParcelDetail>(`/api/parcels/${encodeURIComponent(trackingCode)}`, {
    signal,
  });
}

export function createParcel(body: ParcelCreateRequest, signal?: AbortSignal): Promise<Parcel> {
  return apiRequest<Parcel>("/api/parcels", { method: "POST", body, signal });
}

// The development-only warehouse simulator uses this. Note it takes the
// raw API key as an explicit argument (typed into the simulator screen at
// runtime by the developer) rather than reading it from any stored
// constant - see simulator/WarehouseSimulatorPage.tsx for why.
export function ingestParcelEvent(
  trackingCode: string,
  clientKey: string,
  body: IngestEventRequest,
  signal?: AbortSignal
): Promise<IngestEventResponse> {
  return apiRequest<IngestEventResponse>(
    `/api/ingest/parcels/${encodeURIComponent(trackingCode)}/events`,
    { method: "POST", body, clientKeyHeader: clientKey, signal }
  );
}
