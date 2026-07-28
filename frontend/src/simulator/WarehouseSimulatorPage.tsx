import { useState, type FormEvent } from "react";
import { ingestParcelEvent } from "../api/endpoints";
import type { ApiError, EventType, IngestEventResponse } from "../api/types";

const EVENT_TYPES: EventType[] = [
  "created",
  "picked_up",
  "in_transit",
  "arrived_at_hub",
  "out_for_delivery",
  "delivered",
  "delivery_failed",
  "returned",
  "exception",
];

// This screen never embeds a real API key in source. The developer
// running it locally must have their own fictional warehouse-client key
// (created via the backend, e.g. through a seed script) and paste it in
// here at runtime; nothing is persisted, hardcoded, or committed.
export function WarehouseSimulatorPage() {
  const [clientKey, setClientKey] = useState("");
  const [trackingCode, setTrackingCode] = useState("");
  const [eventId, setEventId] = useState("");
  const [eventType, setEventType] = useState<EventType>("arrived_at_hub");
  const [locationCode, setLocationCode] = useState("");
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [result, setResult] = useState<IngestEventResponse | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setFieldError(null);
    setApiError(null);
    setResult(null);

    if (!clientKey.trim() || !trackingCode.trim() || !eventId.trim()) {
      setFieldError("API key, tracking code, and event ID are all required.");
      return;
    }

    // Prevents accidental double submission from a double-click or a slow
    // network - the button is disabled the instant a request is in flight.
    if (isSubmitting) return;

    setIsSubmitting(true);
    try {
      const response = await ingestParcelEvent(trackingCode.trim(), clientKey.trim(), {
        event_id: eventId.trim(),
        event_type: eventType,
        occurred_at: new Date().toISOString(),
        location_code: locationCode.trim() || undefined,
      });
      setResult(response);
    } catch (err) {
      const apiErr = err as ApiError;
      setApiError(apiErr.message || "The request failed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="dev-tool-page">
      <div className="dev-tool-banner" role="note">
        ⚠ DEVELOPMENT TOOL — sends real requests to the ingestion API. Not part of the
        production dashboard.
      </div>

      <h1>Warehouse event simulator</h1>
      <form onSubmit={handleSubmit} noValidate>
        <label htmlFor="client-key">Warehouse client API key</label>
        <input
          id="client-key"
          value={clientKey}
          onChange={(e) => setClientKey(e.target.value)}
          placeholder="rg_..."
          disabled={isSubmitting}
        />

        <label htmlFor="tracking-code">Parcel tracking code</label>
        <input
          id="tracking-code"
          value={trackingCode}
          onChange={(e) => setTrackingCode(e.target.value)}
          disabled={isSubmitting}
        />

        <label htmlFor="event-id">Event ID (idempotency key)</label>
        <input
          id="event-id"
          value={eventId}
          onChange={(e) => setEventId(e.target.value)}
          placeholder="e.g. wh-2026-00001842"
          disabled={isSubmitting}
        />

        <label htmlFor="event-type">Event type</label>
        <select
          id="event-type"
          value={eventType}
          onChange={(e) => setEventType(e.target.value as EventType)}
          disabled={isSubmitting}
        >
          {EVENT_TYPES.map((t) => (
            <option key={t} value={t}>
              {t.replace(/_/g, " ")}
            </option>
          ))}
        </select>

        <label htmlFor="location-code">Location code (optional)</label>
        <input
          id="location-code"
          value={locationCode}
          onChange={(e) => setLocationCode(e.target.value)}
          placeholder="e.g. HUB-7"
          disabled={isSubmitting}
        />

        {fieldError && (
          <p className="form-error" role="alert">
            {fieldError}
          </p>
        )}
        {apiError && (
          <p className="form-error" role="alert">
            {apiError}
          </p>
        )}

        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Sending…" : "Send event"}
        </button>
      </form>

      {result && (
        <div
          className={`simulator-result simulator-result-${result.outcome}`}
          role="status"
          aria-live="polite"
        >
          <strong>{result.outcome === "accepted" ? "Newly accepted" : "Idempotent retry"}</strong>
          <p>Submission ID: {result.submission_id}</p>
          <p>Parcel event ID: {result.parcel_event_id}</p>
        </div>
      )}
    </div>
  );
}
