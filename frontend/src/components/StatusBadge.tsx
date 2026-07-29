import type { ParcelStatus } from "../api/types";

const LABELS: Record<ParcelStatus, string> = {
  CREATED: "Created",
  IN_TRANSIT: "In transit",
  OUT_FOR_DELIVERY: "Out for delivery",
  DELIVERED: "Delivered",
  EXCEPTION: "Exception",
};

export function StatusBadge({ status }: { status: ParcelStatus }) {
  return <span className={`status-badge status-${status.toLowerCase()}`}>{LABELS[status]}</span>;
}
