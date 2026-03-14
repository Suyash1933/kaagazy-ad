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
import SoapDiagnosisPad from "./pages/diagnosis/SoapDiagnosisPad";
import NinetysDiagnosis from "./pages/diagnosis/NinetysDiagnosis";
import ContinueDiagnosis from "./pages/diagnosis/ContinueDiagnosis";
import DiagnosisComplete from "./pages/diagnosis/DiagnosisComplete";
import RosterPage from "./pages/roster/RosterPage";
import StartVisitPage from "./pages/diagnosis/StartVisitPage";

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

        {/* Standalone pages — no auth required */}
        <Route path="/soap-diagnosis-pad" element={<SoapDiagnosisPad />} />
        <Route path="/90sdiagnosis" element={<NinetysDiagnosis />} />
        <Route path="/continue-diagnosis" element={<ContinueDiagnosis />} />
        <Route path="/diagnosis-complete" element={<DiagnosisComplete />} />
        <Route path="/roster" element={<RosterPage />} />
        <Route path="/start-visit" element={<StartVisitPage />} />

        {/* Default redirect */}
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
