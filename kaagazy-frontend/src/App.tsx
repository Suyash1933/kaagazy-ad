import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { ToastContainer } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";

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
import SoapDiagnosisPad from "./pages/visit/SoapDiagnosisPad";
import NinetysDiagnosis from "./pages/visit/NinetysDiagnosis";
import ContinueDiagnosis from "./pages/visit/ContinueDiagnosis";
import DiagnosisComplete from "./pages/visit/DiagnosisComplete";
import RosterPage from "./pages/roster/RosterPage";
import StartVisitPage from "./pages/visit/StartVisitPage";
import PatientListPage from "./pages/patients/PatientListPage";
import PatientPage from "./pages/patients/PatientPage";
import VitalsTrendPage from "./pages/vitals/VitalsTrendPage";
import { AddPatientProvider, useAddPatient } from "./contexts/AddPatientContext";
import { AddDoctorProvider, useAddDoctor } from "./contexts/AddDoctorContext";
import { BookAppointmentProvider, useBookAppointment } from "./contexts/BookAppointmentContext";
import { AddPatientModal } from "./components/patients";
import { AddDoctorModal } from "./components/doctors";
import { BookAppointmentModal } from "./components/appointments";
import DoctorListPage from "./pages/doctors/DoctorListPage";
import AppointmentsPage from "./pages/appointments/AppointmentsPage";
import AppointmentCalendarPage from "./pages/appointments/AppointmentCalendarPage";
import AppointmentConfirmationPage from "./pages/appointments/AppointmentConfirmationPage";
import ReceptionistQueuePage from "./pages/appointments/ReceptionistQueuePage";

const GlobalModals: React.FC = () => {
  const { isAddPatientModalOpen, closeAddPatientModal } = useAddPatient();
  const { isAddDoctorModalOpen, closeAddDoctorModal } = useAddDoctor();
  const { isBookAppointmentModalOpen, closeBookAppointmentModal } = useBookAppointment();
  return (
    <>
      <AddPatientModal
        isOpen={isAddPatientModalOpen}
        onClose={closeAddPatientModal}
        onSuccess={() => window.dispatchEvent(new Event("patientCreated"))}
      />
      <AddDoctorModal
        isOpen={isAddDoctorModalOpen}
        onClose={closeAddDoctorModal}
        onSuccess={() => window.dispatchEvent(new Event("doctorCreated"))}
      />
      <BookAppointmentModal
        isOpen={isBookAppointmentModalOpen}
        onClose={closeBookAppointmentModal}
        onSuccess={() => window.dispatchEvent(new Event("appointmentCreated"))}
      />
    </>
  );
};

const App: React.FC = () => {
  return (
    <BookAppointmentProvider>
      <AddDoctorProvider>
        <AddPatientProvider>
          <BrowserRouter>
            <ToastContainer position="top-right" autoClose={3000} />
            <GlobalModals />
            <Routes>
              {/* Public routes */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignUpPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route element={<RequireAuthenticated />}>
                <Route path="/auth/role" element={<RoleSelectionPage />} />
              </Route>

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
                <Route path="/soap-diagnosis-pad" element={<SoapDiagnosisPad />} />
                <Route path="/90sdiagnosis" element={<NinetysDiagnosis />} />
                <Route path="/continue-diagnosis" element={<ContinueDiagnosis />} />
                <Route path="/diagnosis-complete" element={<DiagnosisComplete />} />
                <Route path="/roster" element={<RosterPage />} />
                <Route path="/start-visit" element={<StartVisitPage />} />
                <Route path="/patients" element={<PatientListPage />} />
                <Route path="/patients/:id" element={<PatientPage />} />
                <Route path="/vitals/trend" element={<VitalsTrendPage />} />
                {/* TODO(API): /doctors requires admin role — add RequireAdmin guard in Phase 3 */}
                <Route path="/doctors" element={<DoctorListPage />} />
                <Route path="/appointments" element={<AppointmentsPage />} />
                <Route path="/appointments/calendar" element={<AppointmentCalendarPage />} />
                <Route path="/appointments/confirmation/:id" element={<AppointmentConfirmationPage />} />
                <Route path="/appointments/queue" element={<ReceptionistQueuePage />} />
              </Route>

              <Route path="/" element={<Navigate to="/login" replace />} />
              <Route path="*" element={<Navigate to="/login" replace />} />
            </Routes>
          </BrowserRouter>
        </AddPatientProvider>
      </AddDoctorProvider>
    </BookAppointmentProvider>
  );
};

export default App;