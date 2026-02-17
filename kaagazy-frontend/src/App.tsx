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
import DashboardPage from "./pages/dashboard/DashboardPage";
import OnboardingPage from "./pages/onboarding/OnboardingPage";
import PatientPage from "./pages/patients/PatientPage";
import PatientListPage from "./pages/patients/PatientListPage";
import RequireAuth from "./components/RequireAuth";

const GlobalAddPatientModal: React.FC = () => {
  const { isAddPatientModalOpen, closeAddPatientModal } = useAddPatient();
  
  const handleSuccess = () => {
    closeAddPatientModal();
    // Dispatch custom event to refresh patient list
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
          {/* Public */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignUpPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        {/* Protected: must be signed in */}
          <Route path="/patient" element={<RequireAuth><PatientPage /></RequireAuth>} />
          <Route path="/patients" element={<RequireAuth><PatientListPage /></RequireAuth>} />
          <Route path="/patients/add" element={<RequireAuth><PatientPage /></RequireAuth>} />
          <Route path="/patients/:id" element={<RequireAuth><PatientPage /></RequireAuth>} />
          <Route path="/onboarding" element={<RequireAuth><OnboardingPage /></RequireAuth>} />
          <Route path="/dashboard" element={<RequireAuth><DashboardPage /></RequireAuth>} />

        {/* Default */}
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
      </BrowserRouter>
      <GlobalAddPatientModal />
      <ToastContainer position="top-right" autoClose={5000} />
    </AddPatientProvider>
  );
};

export default App;
