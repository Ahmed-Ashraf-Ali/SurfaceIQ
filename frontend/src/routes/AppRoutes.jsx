import { Routes, Route, Navigate, useLocation } from "react-router-dom";
import { useTranslation } from "react-i18next";

import AppLayout from "../layouts/AppLayout";
import { useAuth } from "../hooks/useAuth";

import LoginPage from "../pages/LoginPage";
import InspectionPage from "../pages/InspectionPage";
import HistoryPage from "../pages/HistoryPage";
import InspectionDetailsPage from "../pages/InspectionDetailsPage";
import SettingsPage from "../pages/SettingsPage";
import NotFoundPage from "../pages/NotFoundPage";

function ProtectedRoute({ children }) {
  const { authStatus } = useAuth();
  const { t } = useTranslation();
  const location = useLocation();

  if (authStatus === "loading") {
    return (
      <main className="flex min-h-dvh items-center justify-center bg-[var(--background)] p-8 text-sm text-[var(--muted)]">
        {t("common.loading")}
      </main>
    );
  }

  if (authStatus !== "authenticated") {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname }}
      />
    );
  }

  return children;
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/inspect" replace />} />

        <Route path="inspect" element={<InspectionPage />} />

        <Route path="history" element={<HistoryPage />} />

        <Route
          path="history/:inspectionId"
          element={<InspectionDetailsPage />}
        />

        <Route path="settings" element={<SettingsPage />} />

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
