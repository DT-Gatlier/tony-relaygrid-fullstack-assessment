import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "./AuthContext";

// This guard only improves UX (skip showing a dashboard that will
// immediately 401). It is NOT a security boundary - the backend enforces
// every permission independently on every request, exactly per the
// brief's "Do not hide unauthorized controls as the only authorization
// mechanism" requirement. A user with dev tools open could bypass this
// entirely and would still get 401/403 from the API itself.
export function RequireAuth({ children }: { children: ReactNode }) {
  const { session, isRestoring } = useAuth();

  if (isRestoring) return null;
  if (!session) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
