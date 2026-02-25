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
         * RoleSelectionPage contains its own auth guard (getCurrentUser →
         * redirect to /login if unauthenticated) to prevent unauthenticated
         * access, and its only authenticated API call (setRole) is protected
         * by the Bearer token that the onboarding service attaches.
         */}
        <Route path="/auth/role" element={<RoleSelectionPage />} />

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
