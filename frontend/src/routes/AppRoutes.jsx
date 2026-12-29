import { Route, Routes } from "react-router-dom";
import ProtectedRoute from "../features/auth/ProtectedRoute";
import LoginPage from "../features/auth/LoginPage";
import AppLayout from "../layouts/AppLayout";
import DashboardPage from "../pages/DashboardPage";
import DocumentsPage from "../pages/DocumentsPage";
import RegisterDocumentPage from "../pages/RegisterDocumentPage";
import DocumentDetailPage from "../pages/DocumentDetailPage";
import ApprovalsPage from "../pages/ApprovalsPage";
import RetentionPage from "../pages/RetentionPage";
import DisposalPage from "../pages/DisposalPage";
import AuditPage from "../pages/AuditPage";
import AdminPage from "../pages/AdminPage";
import NotFoundPage from "../pages/NotFoundPage";

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route
          path="documents"
          element={
            <ProtectedRoute permission="document.view">
              <DocumentsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="documents/new"
          element={
            <ProtectedRoute permission="document.create">
              <RegisterDocumentPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="documents/:id"
          element={
            <ProtectedRoute permission="document.view">
              <DocumentDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="approvals"
          element={
            <ProtectedRoute permission="document.approve">
              <ApprovalsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="retention"
          element={
            <ProtectedRoute permission="retention.configure">
              <RetentionPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="disposal"
          element={
            <ProtectedRoute permissions={["disposal.request", "disposal.approve", "destruction.record"]}>
              <DisposalPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="audit"
          element={
            <ProtectedRoute permission="audit.view">
              <AuditPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin"
          element={
            <ProtectedRoute permission="system.configure">
              <AdminPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
