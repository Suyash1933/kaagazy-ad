// src/App.tsx
import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import LoginPage from "./pages/auth/LoginPage";
import SignUpPage from "./pages/auth/SignUpPage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import RoleSelectionPage from "./pages/auth/RoleSelectionPage";
import DashboardPage from "./pages/dashboard/DashboardPage";
import ClinicDetailsPage from "./pages/onboarding/ClinicDetailsPage";
import DocumentUploadPage from "./pages/onboarding/DocumentUploadPage";
import EmailVerificationPage from "./pages/onboarding/EmailVerificationPage";
import RequireAuth from "./components/RequireAuth";
import RequireAuthenticated from "./components/RequireAuthenticated";

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignUpPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        {/*
         * /auth/role sits outside <RequireAuth> intentionally: RequireAuth
         * redirects here when a user is authenticated but has no role, so
         * placing it inside would create an infinite redirect loop.
         *
         * RequireAuthenticated provides defense-in-depth: it verifies a valid
         * Cognito session and redirects to /login if not authenticated, so that
         * unauthenticated access is blocked at the route level regardless of
         * RoleSelectionPage's internal guard.
         */}
        <Route element={<RequireAuthenticated />}>
          <Route path="/auth/role" element={<RoleSelectionPage />} />
        </Route>

        {/* Private routes — RequireAuth enforces authentication and onboarding rules */}
        <Route element={<RequireAuth />}>
          <Route
            path="/onboarding"
            element={<Navigate to="/onboarding/clinic-details" replace />}
          />
          <Route path="/onboarding/clinic-details" element={<ClinicDetailsPage />} />
          <Route path="/onboarding/documents" element={<DocumentUploadPage />} />
          <Route
            path="/onboarding/email-verification"
            element={<EmailVerificationPage />}
          />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Route>

        {/* Default redirect */}
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
