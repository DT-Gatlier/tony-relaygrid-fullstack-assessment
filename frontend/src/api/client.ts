import type { ApiError } from "./types";
import { loadSession } from "./tokenStorage";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  query?: Record<string, string | number | undefined>;
  signal?: AbortSignal;
  // Used only by the ingestion endpoint, which authenticates via API key
  // rather than a user's bearer token.
  clientKeyHeader?: string;
}

function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const url = new URL(path, API_URL);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

// Turns whatever shape the backend (or the network) produced into our one
// normalized ApiError, so every caller only ever handles one error shape.
// IMPORTANT: never logs the raw response body here - it could contain a
// bearer token echoed back in a validation error, for instance - only the
// already-extracted, safe-to-display message.
async function toApiError(response: Response): Promise<ApiError> {
  let code = "unknown_error";
  let message = `Request failed with status ${response.status}.`;

  try {
    const data = await response.json();
    if (typeof data.detail === "string") {
      message = data.detail;
      code = response.status === 401 ? "unauthorized" : "error";
    } else if (data.detail && typeof data.detail === "object" && "message" in data.detail) {
      // Our backend's structured error shape: {"detail": {"error": "...", "message": "..."}}
      code = String(data.detail.error ?? "error");
      message = String(data.detail.message ?? message);
    } else if (Array.isArray(data.detail)) {
      // FastAPI/Pydantic validation error shape
      code = "validation_error";
      message = data.detail
        .map((item: { loc?: unknown[]; msg?: string }) => item.msg)
        .filter(Boolean)
        .join(" ");
    }
  } catch {
    // Response body wasn't JSON (or was empty) - fall back to the generic message above.
  }

  return { status: response.status, code, message };
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const session = loadSession();
  const headers: Record<string, string> = { "Content-Type": "application/json" };

  if (options.clientKeyHeader) {
    headers["X-Client-Key"] = options.clientKeyHeader;
  } else if (session) {
    headers["Authorization"] = `Bearer ${session.token}`;
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, options.query), {
      method: options.method ?? "GET",
      headers,
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: options.signal,
    });
  } catch (err) {
    // A genuine network-level failure (server unreachable, DNS failure,
    // CORS block) never reaches the try/catch above because there's no
    // Response object at all. Re-throw AbortError as-is so callers can
    // distinguish "user cancelled" from "actually failed".
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    const apiError: ApiError = {
      status: 0,
      code: "network_error",
      message: "Could not reach the server. Check your connection and try again.",
    };
    throw apiError;
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
