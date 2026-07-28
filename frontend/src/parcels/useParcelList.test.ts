import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { useParcelList } from "./useParcelList";
import * as endpoints from "../api/endpoints";
import type { ParcelListResponse } from "../api/types";

vi.mock("../api/endpoints");
const mockedListParcels = vi.mocked(endpoints.listParcels);

beforeEach(() => {
  vi.clearAllMocks();
});

function deferred<T>() {
  let resolve!: (v: T) => void;
  const promise = new Promise<T>((r) => (resolve = r));
  return { promise, resolve };
}

describe("useParcelList - stale result protection", () => {
  it("ignores a slow first response that resolves after a newer, faster one", async () => {
    const staleResponse = deferred<ParcelListResponse>();
    const freshResponse: ParcelListResponse = {
      items: [
        {
          id: "fresh-1",
          tracking_code: "FRESH01",
          status: "CREATED",
          description: null,
          created_at: "2026-01-01T00:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 10,
    };

    // First call (search="a") never resolves until we say so.
    // Second call (search="ab") resolves immediately.
    mockedListParcels
      .mockImplementationOnce(() => staleResponse.promise)
      .mockImplementationOnce(() => Promise.resolve(freshResponse));

    const { result, rerender } = renderHook(
      (props: { trackingCode: string }) =>
        useParcelList({ trackingCode: props.trackingCode, status: "", page: 1, pageSize: 10 }),
      { initialProps: { trackingCode: "a" } }
    );

    // Wait for the FIRST debounced request to actually fire (it has a
    // 300ms debounce) before triggering the second one - otherwise the
    // first request would simply get cancelled/never sent, which
    // wouldn't exercise the "stale response arrives late" scenario at all.
    await waitFor(() => expect(mockedListParcels).toHaveBeenCalledTimes(1));

    // Now trigger the second, "fresher" search before the first resolves.
    rerender({ trackingCode: "ab" });

    await waitFor(() => expect(result.current.items).toEqual(freshResponse.items), {
      timeout: 2000,
    });

    // NOW let the stale first request resolve, with different data.
    act(() => {
      staleResponse.resolve({
        items: [
          {
            id: "stale-1",
            tracking_code: "STALE01",
            status: "CREATED",
            description: null,
            created_at: "2026-01-01T00:00:00Z",
          },
        ],
        total: 1,
        page: 1,
        page_size: 10,
      });
    });

    // Give any (incorrect) state update a chance to happen, then assert
    // the fresh result is still what's shown - the stale one must NOT
    // have overwritten it.
    await new Promise((r) => setTimeout(r, 50));
    expect(result.current.items).toEqual(freshResponse.items);
  });
});
