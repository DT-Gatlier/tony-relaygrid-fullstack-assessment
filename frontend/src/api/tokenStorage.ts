// TOKEN STORAGE TRADEOFF (documented here, and in docs/frontend-handover.md):
//
// We store the bearer token in localStorage. The alternative most people
// reach for is an httpOnly cookie set by the server - that's the
// strongest option against XSS (JavaScript literally cannot read it) but
// it requires the backend to set/manage cookies and handle CSRF
// protection, which is a bigger change than this assessment's
// "deliberately simple" bearer-token backend implements.
//
// Given a bearer-token backend (not a cookie-based one), the realistic
// choice is between localStorage and sessionStorage - both are readable
// by any JavaScript running on the page, so both share the same XSS
// exposure. We chose localStorage over sessionStorage because:
//   - it persists across browser restarts (matches "authenticated
//     session restoration" - a user closing and reopening their laptop
//     shouldn't have to log back in every time within the token's
//     lifetime)
//   - sessionStorage is scoped per-tab, which would log a user out when
//     they open a parcel in a new tab - poor experience for an ops
//     dashboard
//
// Mitigations against the shared XSS exposure: tokens are short-lived
// (8 hours, enforced server-side), we never use dangerouslySetInnerHTML
// anywhere in this app, and we never log the token (see api/client.ts).
// A production deployment should move to httpOnly cookies + CSRF tokens.

const TOKEN_KEY = "relaygrid_access_token";
const ROLE_KEY = "relaygrid_role";
const ORG_KEY = "relaygrid_organization_id";

export interface StoredSession {
  token: string;
  role: string;
  organizationId: string;
}

export function saveSession(session: StoredSession): void {
  localStorage.setItem(TOKEN_KEY, session.token);
  localStorage.setItem(ROLE_KEY, session.role);
  localStorage.setItem(ORG_KEY, session.organizationId);
}

export function loadSession(): StoredSession | null {
  const token = localStorage.getItem(TOKEN_KEY);
  const role = localStorage.getItem(ROLE_KEY);
  const organizationId = localStorage.getItem(ORG_KEY);
  if (!token || !role || !organizationId) return null;
  return { token, role, organizationId };
}

export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(ROLE_KEY);
  localStorage.removeItem(ORG_KEY);
}
