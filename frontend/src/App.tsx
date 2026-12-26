import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { AnomalyPage } from "./pages/AnomalyPage";
import { ApprovalsPage } from "./pages/ApprovalsPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { CustomerIntelligencePage } from "./pages/CustomerIntelligencePage";
import { DashboardPage } from "./pages/DashboardPage";
import { DecisionIntelligencePage } from "./pages/DecisionIntelligencePage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { IntelligencePage } from "./pages/IntelligencePage";
import { LoginPage } from "./pages/LoginPage";
import { ModelMonitoringPage } from "./pages/ModelMonitoringPage";
import { ModelsPage } from "./pages/ModelsPage";
import { OrganizationSettingsPage } from "./pages/OrganizationSettingsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { RegisterPage } from "./pages/RegisterPage";
import { SettingsPage } from "./pages/SettingsPage";
import { UserManagementPage } from "./pages/UserManagementPage";
import { WorkflowsPage } from "./pages/WorkflowsPage";

export const App: React.FC = () => {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />

          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route
              path="assistant"
              element={
                <ProtectedRoute requiredPermission="conversations:read">
                  <IntelligencePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="intelligence"
              element={<Navigate to="/assistant" replace />}
            />
            <Route
              path="documents"
              element={
                <ProtectedRoute requiredPermission="documents:read">
                  <DocumentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="models"
              element={
                <ProtectedRoute requiredPermission="models:read">
                  <ModelsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="customer-intelligence"
              element={
                <ProtectedRoute requiredPermission="analytics:read">
                  <CustomerIntelligencePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="anomalies"
              element={
                <ProtectedRoute requiredPermission="analytics:read">
                  <AnomalyPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="workflows"
              element={
                <ProtectedRoute requiredPermission="workflows:read">
                  <WorkflowsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="approvals"
              element={
                <ProtectedRoute requiredPermission="workflows:read">
                  <ApprovalsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="rca"
              element={
                <ProtectedRoute requiredPermission="analytics:read">
                  <DecisionIntelligencePage defaultTab="rca" />
                </ProtectedRoute>
              }
            />
            <Route
              path="decision"
              element={
                <ProtectedRoute requiredPermission="analytics:read">
                  <DecisionIntelligencePage defaultTab="decision" />
                </ProtectedRoute>
              }
            />
            <Route
              path="monitoring"
              element={
                <ProtectedRoute requiredPermission="models:read">
                  <ModelMonitoringPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/users"
              element={
                <ProtectedRoute requiredPermission="users:read">
                  <UserManagementPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/organization"
              element={
                <ProtectedRoute requiredPermission="org:read">
                  <OrganizationSettingsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="audit-logs"
              element={
                <ProtectedRoute requiredPermission="audit:read">
                  <AuditLogsPage />
                </ProtectedRoute>
              }
            />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
};

export default App;
