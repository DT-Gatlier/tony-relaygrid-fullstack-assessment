import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export function Layout({ children }: { children: ReactNode }) {
  const { session, logout } = useAuth();

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header-inner">
          <span className="app-brand">RelayGrid</span>
          {session && (
            <nav aria-label="Main navigation">
              <NavLink to="/parcels" className={({ isActive }) => (isActive ? "nav-active" : "")}>
                Parcels
              </NavLink>
              {import.meta.env.DEV && (
                <NavLink
                  to="/dev/simulator"
                  className={({ isActive }) => (isActive ? "nav-active" : "")}
                >
                  Warehouse simulator
                </NavLink>
              )}
            </nav>
          )}
          {session && (
            <div className="app-header-user">
              <span className="role-pill">{session.role.replace("_", " ")}</span>
              <button type="button" onClick={logout}>
                Sign out
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="app-content">{children}</main>
    </div>
  );
}
