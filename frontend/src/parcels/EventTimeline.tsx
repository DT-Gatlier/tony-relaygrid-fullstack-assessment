import type { ParcelEvent } from "../api/types";
import { EmptyState } from "./../components/StateBlocks";

const EVENT_LABELS: Record<string, string> = {
  created: "Created",
  picked_up: "Picked up",
  in_transit: "In transit",
  arrived_at_hub: "Arrived at hub",
  out_for_delivery: "Out for delivery",
  delivered: "Delivered",
  delivery_failed: "Delivery failed",
  returned: "Returned",
  exception: "Exception",
};

function formatOccurredAt(iso: string): string {
  // Formats for DISPLAY only. The underlying ISO/UTC value from the API
  // is never mutated or re-derived from this formatted string.
  const date = new Date(iso);
  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatMetadata(metadata: Record<string, unknown>): string | null {
  const entries = Object.entries(metadata);
  if (entries.length === 0) return null;
  return entries.map(([key, value]) => `${key}: ${String(value)}`).join(", ");
}

export function EventTimeline({ events }: { events: ParcelEvent[] }) {

  const safeEvents = events ?? [];
  
  if (safeEvents.length === 0) {
    return <EmptyState message="No events recorded yet for this parcel." />;
  }

  return (
    <ol className="event-timeline" aria-label="Parcel event history">
      {safeEvents.map((event) => {
        const metadataText = formatMetadata(event.event_metadata);
        return (
          <li key={event.id} className="event-timeline-item">
            <div className="event-timeline-marker" aria-hidden="true" />
            <div className="event-timeline-body">
              <p className="event-type">{EVENT_LABELS[event.event_type] ?? event.event_type}</p>
              <p className="event-meta">
                <time dateTime={event.occurred_at}>{formatOccurredAt(event.occurred_at)}</time>
                {event.location_code && <span> · {event.location_code}</span>}
              </p>
              {metadataText && <p className="event-metadata-text">{metadataText}</p>}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
