# RelayGrid Frontend Handover

This document is for anyone picking up the RelayGrid dashboard after this
assessment — it explains the contract between the frontend and backend,
the conventions used throughout the codebase, and the decisions a new
contributor needs to know before making changes.

## 1. TypeScript types

All request/response shapes live in `src/api/types.ts` and are hand-kept in
sync with the backend's Pydantic schemas (`backend/app/schemas/*.py`).
There is no code generation step — see [Keeping contracts in sync](#8-keeping-frontend-and-backend-contracts-in-sync)
below for why, and the process for changing this later.

```ts
export type UserRole = "MEMBER" | "ORG_ADMIN" | "PLATFORM_ADMIN";

export type ParcelStatus =
  | "CREATED"
  | "IN_TRANSIT"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "EXCEPTION";

export type EventType =
  | "created"
  | "picked_up"
  | "in_transit"
  | "arrived_at_hub"
  | "out_for_delivery"
  | "delivered"
  | "delivery_failed"
  | "returned"
  | "exception";

export interface Parcel {
  id: string;
  tracking_code: string;
  status: ParcelStatus;
  description: string | null;
  created_at: string; // ISO 8601 UTC, exactly as returned by the API
}

export interface ParcelEvent {
  id: string;
  event_type: EventType;
  occurred_at: string; // ISO 8601 UTC
  location_code: string | null;
  event_metadata: Record<string, unknown>;
}

export interface ParcelDetail extends Parcel {
  events: ParcelEvent[];
}

export interface ApiError {
  status: number; // 0 for network-level failures (no response at all)
  code: string;   // machine-readable, e.g. "invalid_api_key", "not_found"
  message: string; // human-readable, safe to render directly
}
```

The full set of types (`LoginRequest`/`LoginResponse`, `ParcelListResponse`,
`ParcelCreateRequest`, `IngestEventRequest`/`IngestEventResponse`) is in
`src/api/types.ts`.

## 2. Endpoint examples

All calls go through `src/api/endpoints.ts`, which wraps the generic
client in `src/api/client.ts`. Nothing in the app calls `fetch` directly.

```ts
import { login, listParcels, getParcel, createParcel, ingestParcelEvent } from "../api/endpoints";

// Sign in
const session = await login({ email: "admin@acme.test", password: "..." });
// -> { access_token, token_type, role, organization_id }

// List with search/filter/pagination
const page = await listParcels({ tracking_code: "ABC", status: "IN_TRANSIT", page: 1, page_size: 10 });
// -> { items: Parcel[], total, page, page_size }

// Detail (includes event history)
const parcel = await getParcel("ABC123");
// -> Parcel & { events: ParcelEvent[] }

// Create (ORG_ADMIN / PLATFORM_ADMIN only - backend enforces this)
const created = await createParcel({ tracking_code: "NEW001", description: "Optional" });

// Ingest an event (warehouse client API key, not a user token)
const result = await ingestParcelEvent("ABC123", rawApiKey, {
  event_id: "wh-2026-00001842",
  event_type: "arrived_at_hub",
  occurred_at: new Date().toISOString(),
  location_code: "HUB-7",
});
// -> { submission_id, outcome: "accepted" | "duplicate", parcel_event_id, event_type, occurred_at, location_code }
```

## 3. Role behavior

Three roles come back from `/api/auth/login` and are stored in the
session: `MEMBER`, `ORG_ADMIN`, `PLATFORM_ADMIN`.

| Role | Read parcels | Create parcels | Notes |
|---|---|---|---|
| `MEMBER` | own org only | ❌ | `+ New parcel` button hidden (see below) |
| `ORG_ADMIN` | own org only | ✅ own org only | |
| `PLATFORM_ADMIN` | own org by default, or any org via `organization_id` query param | ✅ same | not exercised by the dashboard UI directly today — see note below |

**Critical rule: role checks in the UI are convenience only.** Every
permission is re-enforced by the backend on every request regardless of
what the frontend shows or hides. For example, `ParcelListPage.tsx` hides
the create button for a `MEMBER`:

```tsx
const canCreate = session?.role === "ORG_ADMIN" || session?.role === "PLATFORM_ADMIN";
...
{canCreate && !showCreateForm && <button onClick={() => setShowCreateForm(true)}>+ New parcel</button>}
```

If a `MEMBER` somehow triggers the create request anyway (e.g. via dev
tools), the backend independently returns `403` and the form surfaces
that as a normal API error — the UI check is not the security boundary.

`PLATFORM_ADMIN` cross-organization viewing (`organization_id` query
param) is implemented and tested on the backend, but the current
dashboard UI doesn't yet expose an org-picker for platform admins - it
always operates on the signed-in user's own organization. Flagged as a
known gap; see assumptions below.

## 4. Structured error handling

Every API call that fails - network error, validation error, or a
structured backend error - resolves to exactly one shape, `ApiError`,
normalized in `src/api/client.ts`:

```ts
export interface ApiError {
  status: number;
  code: string;
  message: string;
}
```

The client (`toApiError`) handles three backend error shapes and
collapses them all into this one:

1. **FastAPI's plain string `detail`** (e.g. auth failures) → `message` = that string.
2. **Our structured `{"detail": {"error": "...", "message": "..."}}`** (ingestion endpoint) → `code`/`message` pulled from those fields.
3. **Pydantic validation arrays** (`{"detail": [{"msg": "..."}, ...]}`) → messages joined together, `code = "validation_error"`.
4. **A genuine network failure** (server unreachable) → `{ status: 0, code: "network_error", message: "Could not reach the server..." }`.

Every component that calls the API only ever has to handle this one
shape - see `ParcelCreateForm.tsx` or `LoginPage.tsx` for the pattern:

```tsx
try {
  await createParcel({ tracking_code: trimmed });
} catch (err) {
  const apiErr = err as ApiError;
  setApiError(
    apiErr.status === 409 ? "A parcel with this tracking code already exists." :
    apiErr.status === 403 ? "You don't have permission to create parcels." :
    apiErr.message || "Could not create the parcel. Please try again."
  );
}
```

## 5. Loading, empty, forbidden, and not-found states

These are handled consistently via `src/components/StateBlocks.tsx`
(`LoadingState`, `EmptyState`, `ErrorState`) rather than each page
inventing its own markup.

- **Loading**: shown while a request is in flight (`ParcelListPage`,
  `ParcelDetailPage`). Uses `role="status" aria-live="polite"` so screen
  readers announce it.
- **Empty**: zero results is explicitly distinguished from an error -
  e.g. `EventTimeline` shows "No events recorded yet for this parcel."
  only when `events` is a genuinely empty (not missing/errored) array.
- **Forbidden (403)**: surfaced as a normal `ErrorState`/form error with
  a human message ("You don't have permission to..."), not a blank
  screen or a silent no-op.
- **Not found (404)**: `ParcelDetailPage` checks `error?.status === 404`
  specifically and shows "No parcel was found with this tracking code."
  distinct from other errors, which get a generic message + "Try again."

## 6. Pagination assumptions

- The backend returns `{ items, total, page, page_size }` from
  `GET /api/parcels`. The frontend computes `totalPages = ceil(total / page_size)` client-side rather than requiring the backend to send it.
- Page size is fixed at `10` in the UI (`PAGE_SIZE` constant in
  `ParcelListPage.tsx`) - there's no page-size selector. This was a
  scope decision for the assessment; a real product would likely make it
  configurable.
- Changing the search text or status filter always resets to page `1`
  (see the `setPage(1)` calls next to `setTrackingCode`/`setStatus`) - a
  stale page number from a previous, larger result set would otherwise
  silently show "no results" against a new, smaller one.
- Pagination is **not** encoded in the URL (e.g. no `?page=2` query
  param). A refresh returns to page 1. Known limitation - see below.

## 7. Example API-client function using `AbortController`

Every list/detail fetch is cancellable. Here's the pattern used
throughout (`src/parcels/useParcelList.ts` is the fullest example; this
is a trimmed illustration):

```ts
useEffect(() => {
  const controller = new AbortController();

  listParcels({ tracking_code: search, page }, controller.signal)
    .then((response) => {
      if (controller.signal.aborted) return; // guard against a stale response
      setItems(response.items);
    })
    .catch((err: unknown) => {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (controller.signal.aborted) return;
      setError(err as ApiError);
    });

  return () => controller.abort(); // cancel on unmount OR when deps change again
}, [search, page]);
```

Two things worth calling out for whoever extends this:

- **Aborting alone is not enough.** A mocked/slow response can still
  resolve *after* abort() was called (the promise doesn't necessarily
  reject), so every state-setting callback also explicitly checks
  `controller.signal.aborted` before touching state. This is what
  actually prevents a stale, superseded search result from overwriting a
  fresher one - it's tested directly in `useParcelList.test.ts`.
- The tracking-code search additionally debounces 300ms before firing
  (see `useParcelList.ts`) so rapid typing doesn't fire a request per
  keystroke; status/page changes fire immediately.

## 8. Keeping frontend and backend contracts in sync

There is no shared-schema code generation (e.g. OpenAPI → TS types) in
this assessment - types in `src/api/types.ts` are hand-written to mirror
`backend/app/schemas/*.py` field-for-field, and comments in both files
point at each other. This was a deliberate scope tradeoff for a
small, fixed-scope assessment.

**Before a real production release**, this should be automated - FastAPI
already generates an OpenAPI schema for free at `/openapi.json`; a tool
like `openapi-typescript` could generate `src/api/types.ts` in CI,
turning today's "keep these in sync by hand" convention into "these
cannot drift, or the build fails." Until then, the practical process is:
whenever a backend Pydantic schema changes, the corresponding TS
interface must be updated in the same PR (backend and frontend types
should never be split across separate PRs), and CI should ideally run
the frontend's `tsc --noEmit` against a contract test that hits the real
API shape - not implemented here, but the natural next step.

## 9. Security considerations for token handling

The bearer token returned by `/api/auth/login` is stored in
`localStorage` (`src/api/tokenStorage.ts`), which is the single place
this decision lives. Full reasoning is in that file's header comment;
summarized:

- **Tradeoff accepted**: localStorage (like sessionStorage) is readable
  by any JavaScript running on the page, so both share the same XSS
  exposure. We chose localStorage over sessionStorage specifically
  because it persists across browser restarts (required for
  "authenticated session restoration") and isn't scoped per-tab (a user
  opening a parcel in a new tab shouldn't be logged out).
- **Mitigations**: tokens expire server-side after 8 hours
  (`ACCESS_TOKEN_TTL_SECONDS` in `backend/app/security/tokens.py`); the
  app never uses `dangerouslySetInnerHTML` anywhere; the token is never
  logged (see below).
- **What a production deployment should do instead**: move to an
  httpOnly cookie set by the backend (JavaScript literally cannot read
  it, closing the XSS exposure entirely), which requires the backend to
  also implement CSRF protection - a bigger change than this
  assessment's deliberately simple bearer-token backend, and explicitly
  out of scope here.
- **No token in URLs, logs, or analytics**: the token is only ever read
  from `tokenStorage.ts` and attached as an `Authorization: Bearer ...`
  header (`src/api/client.ts`). It's never included in a query string,
  never passed to `console.log`, and the API client's error handling
  (`toApiError`) is deliberately careful not to log entire raw response
  bodies, since a validation error could in principle echo request data
  back.
- **Sign-out** (`AuthContext.logout`) clears all three localStorage keys
  (token, role, organization id) synchronously - there's no server-side
  token revocation (see the tradeoff noted in
  `backend/app/security/tokens.py`: this token scheme is stateless and
  not revocable before natural expiry, mitigated by the short lifetime).

## Known limitations / assumptions (frontend)

- Pagination state isn't reflected in the URL (see §6).
- `PLATFORM_ADMIN` cross-org viewing exists on the backend and is
  tested, but has no dedicated org-switcher UI yet (see §3).
- Page size is fixed, not user-configurable.
- The warehouse simulator (`src/simulator/WarehouseSimulatorPage.tsx`)
  requires manually pasting a warehouse client's API key at runtime each
  session - there's no key-management UI, since that was out of scope
  for this assessment.
- No automated contract test between frontend types and the live
  OpenAPI schema yet (see §8) - currently a manual-sync convention.
