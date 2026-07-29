import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getParcel } from "../api/endpoints";
import type { ApiError, ParcelDetail } from "../api/types";
import { StatusBadge } from "../components/StatusBadge";
import { ErrorState, LoadingState } from "../components/StateBlocks";
import { EventTimeline } from "./EventTimeline";

export function ParcelDetailPage() {
  const { trackingCode } = useParams<{ trackingCode: string }>();
  const [parcel, setParcel] = useState<ParcelDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (!trackingCode) return;
    const controller = new AbortController();
    setIsLoading(true);
    setError(null);

    getParcel(trackingCode, controller.signal)
      .then(setParcel)
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err as ApiError);
      })
      .finally(() => {
        if (!controller.signal.aborted) setIsLoading(false);
      });

    return () => controller.abort();
  }, [trackingCode]);

  if (isLoading) return <LoadingState label="Loading parcel…" />;

  if (error?.status === 404) {
    return (
      <div className="parcel-detail-page">
        <Link to="/parcels">&larr; Back to parcels</Link>
        <ErrorState message="No parcel was found with this tracking code." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="parcel-detail-page">
        <Link to="/parcels">&larr; Back to parcels</Link>
        <ErrorState
          message={error.message || "Could not load this parcel."}
          onRetry={() => window.location.reload()}
        />
      </div>
    );
  }

  if (!parcel) return null;

  return (
    <div className="parcel-detail-page">
      <Link to="/parcels">&larr; Back to parcels</Link>
      <div className="page-header">
        <h1>{parcel.tracking_code}</h1>
        <StatusBadge status={parcel.status} />
      </div>
      {parcel.description && <p className="parcel-description">{parcel.description}</p>}

      <h2>Event history</h2>
      <EventTimeline events={parcel.events} />
    </div>
  );
}
