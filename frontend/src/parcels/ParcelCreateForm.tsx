import { useState, type FormEvent } from "react";
import { createParcel } from "../api/endpoints";
import type { ApiError, Parcel } from "../api/types";

export function ParcelCreateForm({
  onCreated,
  onCancel,
}: {
  onCreated: (parcel: Parcel) => void;
  onCancel: () => void;
}) {
  const [trackingCode, setTrackingCode] = useState("");
  const [description, setDescription] = useState("");
  const [fieldError, setFieldError] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setFieldError(null);
    setApiError(null);

    const trimmed = trackingCode.trim();
    if (!trimmed) {
      setFieldError("Tracking code is required.");
      return;
    }
    if (trimmed.length > 64) {
      setFieldError("Tracking code must be 64 characters or fewer.");
      return;
    }

    setIsSubmitting(true);
    try {
      const parcel = await createParcel({
        tracking_code: trimmed,
        description: description.trim() || undefined,
      });
      onCreated(parcel);
    } catch (err) {
      const apiErr = err as ApiError;
      setApiError(
        apiErr.status === 409
          ? "A parcel with this tracking code already exists."
          : apiErr.status === 403
            ? "You don't have permission to create parcels."
            : apiErr.message || "Could not create the parcel. Please try again."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form className="parcel-create-form" onSubmit={handleSubmit} noValidate>
      <h2>New parcel</h2>

      <label htmlFor="tracking_code">Tracking code</label>
      <input
        id="tracking_code"
        value={trackingCode}
        onChange={(e) => setTrackingCode(e.target.value)}
        disabled={isSubmitting}
        maxLength={64}
      />

      <label htmlFor="description">Description (optional)</label>
      <input
        id="description"
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        disabled={isSubmitting}
        maxLength={500}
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

      <div className="form-actions">
        <button type="button" onClick={onCancel} disabled={isSubmitting}>
          Cancel
        </button>
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Creating…" : "Create parcel"}
        </button>
      </div>
    </form>
  );
}
