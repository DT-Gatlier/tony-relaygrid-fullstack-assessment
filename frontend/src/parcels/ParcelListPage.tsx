import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { StatusBadge } from "../components/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBlocks";
import { useParcelList } from "./useParcelList";
import { ParcelCreateForm } from "./ParcelCreateForm";
import type { ParcelStatus } from "../api/types";

const PAGE_SIZE = 10;
const STATUS_OPTIONS: ParcelStatus[] = [
  "CREATED",
  "IN_TRANSIT",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
  "EXCEPTION",
];

export function ParcelListPage() {
  const { session } = useAuth();
  const canCreate = session?.role === "ORG_ADMIN" || session?.role === "PLATFORM_ADMIN";

  const [trackingCode, setTrackingCode] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [showCreateForm, setShowCreateForm] = useState(false);

  const { items, total, isLoading, error, reload } = useParcelList({
    trackingCode,
    status,
    page,
    pageSize: PAGE_SIZE,
  });

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="parcel-list-page">
      <div className="page-header">
        <h1>Parcels</h1>
        {canCreate && !showCreateForm && (
          <button type="button" onClick={() => setShowCreateForm(true)}>
            + New parcel
          </button>
        )}
      </div>

      {showCreateForm && (
        <ParcelCreateForm
          onCreated={() => {
            setShowCreateForm(false);
            reload();
          }}
          onCancel={() => setShowCreateForm(false)}
        />
      )}

      <div className="parcel-filters">
        <label htmlFor="search">
          Search by tracking code
          <input
            id="search"
            value={trackingCode}
            onChange={(e) => {
              setTrackingCode(e.target.value);
              setPage(1);
            }}
            placeholder="e.g. ABC123"
          />
        </label>

        <label htmlFor="status-filter">
          Status
          <select
            id="status-filter"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {s.replace(/_/g, " ")}
              </option>
            ))}
          </select>
        </label>
      </div>

      {isLoading && <LoadingState label="Loading parcels…" />}

      {!isLoading && error && (
        <ErrorState message={error.message || "Could not load parcels."} onRetry={reload} />
      )}

      {!isLoading && !error && items.length === 0 && (
        <EmptyState message="No parcels match your search." />
      )}

      {!isLoading && !error && items.length > 0 && (
        <>
          <table className="parcel-table">
            <caption className="sr-only">Parcel list</caption>
            <thead>
              <tr>
                <th scope="col">Tracking code</th>
                <th scope="col">Status</th>
                <th scope="col">Description</th>
              </tr>
            </thead>
            <tbody>
              {items.map((parcel) => (
                <tr key={parcel.id}>
                  <td>
                    <Link to={`/parcels/${encodeURIComponent(parcel.tracking_code)}`}>
                      {parcel.tracking_code}
                    </Link>
                  </td>
                  <td>
                    <StatusBadge status={parcel.status} />
                  </td>
                  <td>{parcel.description || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <nav className="pagination" aria-label="Pagination">
            <button type="button" onClick={() => setPage((p) => p - 1)} disabled={page <= 1}>
              Previous
            </button>
            <span>
              Page {page} of {totalPages}
            </span>
            <button
              type="button"
              onClick={() => setPage((p) => p + 1)}
              disabled={page >= totalPages}
            >
              Next
            </button>
          </nav>
        </>
      )}
    </div>
  );
}
