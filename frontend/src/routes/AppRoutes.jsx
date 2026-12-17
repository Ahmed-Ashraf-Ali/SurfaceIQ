import { Routes, Route, Navigate } from "react-router-dom";

import AppLayout from "../layouts/AppLayout";

import InspectionPage from "../pages/InspectionPage";
import HistoryPage from "../pages/HistoryPage";
import InspectionDetailsPage from "../pages/InspectionDetailsPage";
import SettingsPage from "../pages/SettingsPage";
import NotFoundPage from "../pages/NotFoundPage";

export default function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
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
