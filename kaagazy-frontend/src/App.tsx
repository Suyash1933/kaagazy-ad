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
import ClinicalVisitPage from "./pages/visit/ClinicalVisitPage";

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignUpPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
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

        {/* Standalone visit page — no auth required */}
        <Route path="/visit" element={<ClinicalVisitPage />} />

        {/* Default redirect */}
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
