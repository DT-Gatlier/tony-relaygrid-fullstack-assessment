import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import { LoginPage } from "./auth/LoginPage";
import { RequireAuth } from "./auth/RequireAuth";
import { Layout } from "./components/Layout";
import { ParcelListPage } from "./parcels/ParcelListPage";
import { ParcelDetailPage } from "./parcels/ParcelDetailPage";
import { WarehouseSimulatorPage } from "./simulator/WarehouseSimulatorPage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/parcels"
              element={
                <RequireAuth>
                  <ParcelListPage />
                </RequireAuth>
              }
            />
            <Route
              path="/parcels/:trackingCode"
              element={
                <RequireAuth>
                  <ParcelDetailPage />
                </RequireAuth>
              }
            />
            {import.meta.env.DEV && (
              <Route
                path="/dev/simulator"
                element={
                  <RequireAuth>
                    <WarehouseSimulatorPage />
                  </RequireAuth>
                }
              />
            )}
            <Route path="/" element={<Navigate to="/parcels" replace />} />
            <Route path="*" element={<Navigate to="/parcels" replace />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AuthProvider>
  );
}
