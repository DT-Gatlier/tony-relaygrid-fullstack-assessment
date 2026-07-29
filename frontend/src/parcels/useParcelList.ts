import { useEffect, useRef, useState } from "react";
import { listParcels } from "../api/endpoints";
import type { ApiError, Parcel } from "../api/types";

interface UseParcelListParams {
  trackingCode: string;
  status: string;
  page: number;
  pageSize: number;
}

interface UseParcelListResult {
  items: Parcel[];
  total: number;
  isLoading: boolean;
  error: ApiError | null;
  reload: () => void;
}

export function useParcelList(params: UseParcelListParams): UseParcelListResult {
  const [items, setItems] = useState<Parcel[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  // Tracks the controller for the most recently issued request, so that
  // if params change again before a response arrives, we can abort the
  // now-stale request instead of letting it race the newest one and
  // potentially overwrite fresher results with older ones.
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    setIsLoading(true);
    setError(null);

    // A small debounce on the tracking-code search specifically, so we
    // don't fire a request on every keystroke - status/page changes are
    // deliberate clicks and go immediately.
    const delay = params.trackingCode ? 300 : 0;
    const timer = window.setTimeout(() => {
      listParcels(
        {
          tracking_code: params.trackingCode || undefined,
          status: params.status || undefined,
          page: params.page,
          page_size: params.pageSize,
        },
        controller.signal
      )
        .then((response) => {
          // Guard against a slow, now-superseded request resolving AFTER
          // a newer one already landed - without this check, a stale
          // response arriving late could overwrite fresher results.
          if (controller.signal.aborted) return;
          setItems(response.items);
          setTotal(response.total);
        })
        .catch((err: unknown) => {
          if (controller.signal.aborted) return;
          if (err instanceof DOMException && err.name === "AbortError") return;
          setError(err as ApiError);
        })
        .finally(() => {
          if (!controller.signal.aborted) setIsLoading(false);
        });
    }, delay);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [params.trackingCode, params.status, params.page, params.pageSize, reloadTick]);

  return { items, total, isLoading, error, reload: () => setReloadTick((t) => t + 1) };
}
