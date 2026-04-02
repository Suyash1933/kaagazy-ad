// src/App.tsx
import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { ToastContainer } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";

import { AddPatientProvider, useAddPatient } from "./contexts/AddPatientContext";
import { AddPatientModal } from "./components/patients";
import LoginPage from "./pages/auth/LoginPage";
import SignUpPage from "./pages/auth/SignUpPage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import RoleSelectionPage from "./pages/auth/RoleSelectionPage";
import DashboardPage from "./pages/dashboard/DashboardPage";
import ClinicDetailsPage from "./pages/onboarding/ClinicDetailsPage";
import DocumentUploadPage from "./pages/onboarding/DocumentUploadPage";
import EmailVerificationPage from "./pages/onboarding/EmailVerificationPage";
import PatientPage from "./pages/patients/PatientPage";
import PatientListPage from "./pages/patients/PatientListPage";
import RequireAuth from "./components/RequireAuth";
import RequireAuthenticated from "./components/RequireAuthenticated";
import VitalsTrendPage from "./pages/vitals/VitalsTrendPage";

const GlobalAddPatientModal: React.FC = () => {
  const { isAddPatientModalOpen, closeAddPatientModal } = useAddPatient();

  const handleSuccess = () => {
    closeAddPatientModal();
    window.dispatchEvent(new CustomEvent('patientCreated'));
  };

  return (
    <AddPatientModal
      isOpen={isAddPatientModalOpen}
      onClose={closeAddPatientModal}
      onSuccess={handleSuccess}
    />
  );
};

const App: React.FC = () => {
  return (
    <AddPatientProvider>
      <BrowserRouter>
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignUpPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route element={<RequireAuthenticated />}>
            <Route path="/auth/role" element={<RoleSelectionPage />} />
          </Route>

          {/* Private routes — RequireAuth enforces authentication and onboarding rules */}
          <Route element={<RequireAuth />}>
            <Route path="/onboarding" element={<Navigate to="/onboarding/clinic-details" replace />} />
            <Route path="/onboarding/clinic-details" element={<ClinicDetailsPage />} />
            <Route path="/onboarding/documents" element={<DocumentUploadPage />} />
            <Route path="/onboarding/email-verification" element={<EmailVerificationPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/patients" element={<PatientListPage />} />
            <Route path="/patients/add" element={<PatientPage />} />
            <Route path="/patients/:id" element={<PatientPage />} />
          </Route>

          {/* Standalone pages */}
          <Route path="/vitals-trend" element={<VitalsTrendPage />} />

          {/* Default redirect */}
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
        <GlobalAddPatientModal />
        <ToastContainer position="top-right" autoClose={5000} />
      </BrowserRouter>
    </AddPatientProvider>
  );
};

export default App;
