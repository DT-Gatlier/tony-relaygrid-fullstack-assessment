import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { login as loginRequest } from "../api/endpoints";
import type { ApiError, UserRole } from "../api/types";
import { clearSession, loadSession, saveSession } from "../api/tokenStorage";

interface Session {
  role: UserRole;
  organizationId: string;
}

interface AuthContextValue {
  session: Session | null;
  isRestoring: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// Restoring the session happens synchronously from localStorage (no
// network round-trip needed - the token itself was already verified by
// the backend at login time and carries its own expiry). We intentionally
// do NOT store the token in React state anywhere outside tokenStorage.ts,
// so it can never accidentally end up in a console.log of the whole
// session object, a React DevTools inspection, or a Sentry breadcrumb.
function restoreSession(): Session | null {
  const stored = loadSession();
  if (!stored) return null;
  return { role: stored.role as UserRole, organizationId: stored.organizationId };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(() => restoreSession());
  // Kept for API symmetry / future async restoration (e.g. a "verify
  // token" call); restoration is currently synchronous so this is always
  // false, but callers can rely on it existing without changes later.
  const [isRestoring] = useState(false);

  const login = useCallback(async (email: string, password: string) => {
    const response = await loginRequest({ email, password });
    saveSession({
      token: response.access_token,
      role: response.role,
      organizationId: response.organization_id,
    });
    setSession({ role: response.role, organizationId: response.organization_id });
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setSession(null);
  }, []);

  const value = useMemo(
    () => ({ session, isRestoring, login, logout }),
    [session, isRestoring, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}

export type { ApiError };
