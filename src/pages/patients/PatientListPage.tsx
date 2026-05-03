import React, { useState, useMemo, useEffect, useRef } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { toast } from "react-toastify";
import { useAddPatient } from "../../contexts/AddPatientContext";
import { PatientAPI } from "../../services/patient.service";
import type { PatientDbRecord } from "../../schemas/patient.schema";

import Sidebar from "../../components/Sidebar";
import { SearchBar, CategoryFilters, PatientTable, Patient } from "../../components/patients";

const initialCategories = [
  { id: "all", label: "All" },
  { id: "oncology", label: "Oncology" },
  { id: "hematology", label: "Hematology" },
  { id: "derma", label: "Derma" },
];

const calculateAge = (dateOfBirth: string): number => {
  const dob = new Date(dateOfBirth);
  const today = new Date();
  let age = today.getFullYear() - dob.getFullYear();
  const monthDiff = today.getMonth() - dob.getMonth();
  
  if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < dob.getDate())) {
    age--;
  }
  
  return age;
};

const mapDbPatientToPatient = (dbPatient: PatientDbRecord): Patient => {
  const avatarColors = ["#8B5CF6", "#00B8DB", "#FF006B", "#059669", "#F59E0B", "#2563EB", "#DC2626"];
  const randomColor = avatarColors[Math.floor(Math.random() * avatarColors.length)];

  // Extract contact number - handle both flat and nested structure
  const contactNumber = dbPatient.contact_number || dbPatient.contact?.contact_number || "N/A";
  const displayContact = contactNumber !== "N/A" ? contactNumber.replace(/^\+91/, "") : "N/A";

  return {
    id: dbPatient.patient_id || "",
    name: dbPatient.name || `${dbPatient.first_name} ${dbPatient.last_name}`,
    avatarColor: randomColor,
    consultationType: "Consultation",
    patientSince: new Date(dbPatient.created_at || Date.now()).toLocaleDateString("en-US", { month: "short", day: "2-digit", year: "numeric" }),
    age: calculateAge(dbPatient.date_of_birth),
    gender: dbPatient.gender,
    bloodGroup: dbPatient.blood_group || "N/A",
    contact: displayContact,
    lastVisit: new Date(dbPatient.updated_at || Date.now()).toLocaleDateString("en-US", { month: "short", day: "2-digit", year: "numeric" }),
    status: dbPatient.is_active ? "Active" : "Inactive",
  };
};

const PatientListPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { openAddPatientModal } = useAddPatient();
  const [searchQuery, setSearchQuery] = useState("");
  const [filterOption, setFilterOption] = useState("all");
  const [activeCategory, setActiveCategory] = useState("all");
  const [categories, setCategories] = useState(initialCategories);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 9;
  const [deleteConfirmation, setDeleteConfirmation] = useState<{ isOpen: boolean; patientId: string | null }>({ isOpen: false, patientId: null });

  const hasFetchedRef = useRef(false);

  useEffect(() => {
    if (!hasFetchedRef.current) {
      hasFetchedRef.current = true;
      fetchPatients();
    }
  }, []);

  // Check for navigation state to open Add Patient modal
  useEffect(() => {
    const state = location.state as { openAddModal?: boolean };
    if (state?.openAddModal) {
      openAddPatientModal();
      // Clear the state so modal doesn't reopen on refresh
      navigate("/patients", { replace: true, state: {} });
    }
  }, [location, navigate, openAddPatientModal]);

  // Listen for patient created event from global modal
  useEffect(() => {
    const handlePatientCreated = () => {
      fetchPatients();
    };
    
    window.addEventListener('patientCreated', handlePatientCreated as EventListener);
    return () => {
      window.removeEventListener('patientCreated', handlePatientCreated as EventListener);
    };
  }, []);

  const fetchPatients = async () => {
    try {
      setLoading(true);
      const response = await PatientAPI.getAll();
      console.log("API Response:", response);
      
      const dbPatients = Array.isArray(response) ? response : [];
      console.log("First patient contact data:", dbPatients[0]?.contact);
      const mappedPatients = dbPatients.map(mapDbPatientToPatient);
      setPatients(mappedPatients);
    } catch (error) {
      toast.error("Failed to load patients");
      console.error("Error fetching patients:", error);
    } finally {
      setLoading(false);
    }
  };

  // Filter patients based on search query, filter option, and category
  const filteredPatients = useMemo(() => {
    return patients.filter((patient) => {
      // Search filter (search as you type)
      const matchesSearch =
        searchQuery === "" ||
        patient.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        patient.contact.includes(searchQuery) ||
        patient.consultationType.toLowerCase().includes(searchQuery.toLowerCase());

      // Status filter
      const matchesFilter =
        filterOption === "all" ||
        patient.status.toLowerCase() === filterOption.toLowerCase();

      // Category filter
      const matchesCategory =
        activeCategory === "all" ||
        patient.consultationType.toLowerCase() === activeCategory.toLowerCase();

      return matchesSearch && matchesFilter && matchesCategory;
    });
  }, [patients, searchQuery, filterOption, activeCategory]);

  // Pagination calculations
  const totalPages = Math.ceil(filteredPatients.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const paginatedPatients = filteredPatients.slice(startIndex, endIndex);

  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [searchQuery, filterOption, activeCategory]);

  const handleAddCategory = (label: string) => {
    const newCategory = {
      id: label.toLowerCase().replace(/\s+/g, "-"),
      label,
    };
    setCategories([...categories, newCategory]);
  };

  const handleDeletePatient = (patientId: string) => {
    setDeleteConfirmation({ isOpen: true, patientId });
  };

  const confirmDelete = async () => {
    if (!deleteConfirmation.patientId) return;

    try {
      await PatientAPI.delete(deleteConfirmation.patientId);
      setPatients(patients.filter((p) => p.id !== deleteConfirmation.patientId));
      toast.success("Patient deleted successfully");
      setDeleteConfirmation({ isOpen: false, patientId: null });
    } catch (error) {
      console.error("Error deleting patient:", error);
      toast.error("Failed to delete patient");
      setDeleteConfirmation({ isOpen: false, patientId: null });
    }
  };

  const cancelDelete = () => {
    setDeleteConfirmation({ isOpen: false, patientId: null });
  };

  const handleViewPatient = (patient: Patient) => {
    navigate(`/patients/${patient.id}`, { state: { patient } });
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7]">
      <Sidebar />

      {/* Content offset for fixed sidebar */}
      <div className="lg:pl-[84px] pt-14 lg:pt-0 min-h-screen">
      {/* Main Content */}
      <div className="flex-1 min-w-0 px-2 py-2 md:p-4">
        <div className="mx-auto max-w-6xl">
          {/* Header with Search and Action Buttons */}
          <div className="mb-4 md:mb-6 flex flex-col gap-3 md:flex-row md:flex-wrap md:items-center md:justify-between md:gap-4">
            <SearchBar
              searchQuery={searchQuery}
              onSearchChange={setSearchQuery}
              filterOption={filterOption}
              onFilterChange={setFilterOption}
            />

            <div className="flex items-center gap-2 md:gap-3">
              <button className="flex flex-1 items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 md:flex-none md:px-4 md:py-2.5 md:text-sm">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="md:h-4 md:w-4">
                  <path d="M12 5v14M5 12h14"/>
                </svg>
                <span className="whitespace-nowrap">New Appointment</span>
              </button>
              <button
                className="flex flex-1 items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 md:flex-none md:px-4 md:py-2.5 md:text-sm"
                onClick={openAddPatientModal}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="md:h-4 md:w-4">
                  <path d="M12 5v14M5 12h14"/>
                </svg>
                <span className="whitespace-nowrap">New Patient</span>
              </button>
            </div>
          </div>

          {/* Category Filters */}
          <div className="mb-4 md:mb-6 overflow-x-auto scrollbar-hide">
            <CategoryFilters
              categories={categories}
              activeCategory={activeCategory}
              onCategoryChange={setActiveCategory}
              onAddCategory={handleAddCategory}
            />
          </div>

          {/* Patient Table */}
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="text-slate-500">Loading patients...</div>
            </div>
          ) : (
            <>
              <PatientTable
                patients={paginatedPatients}
                onDelete={handleDeletePatient}
                onView={handleViewPatient}
                filterOption={filterOption}
                onFilterChange={setFilterOption}
              />

              {/* Pagination */}
              {filteredPatients.length > 0 && (
                <div className="mt-6 flex items-center justify-between border-t border-slate-200 pt-4">
                  <div className="text-sm text-slate-600">
                    Showing {startIndex + 1} to {Math.min(endIndex, filteredPatients.length)} of {filteredPatients.length} patients
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                      disabled={currentPage === 1}
                      className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      Previous
                    </button>
                    <div className="flex items-center gap-1">
                      {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                        <button
                          key={page}
                          onClick={() => setCurrentPage(page)}
                          className={`h-10 w-10 rounded-lg text-sm font-medium transition-colors ${
                            currentPage === page
                              ? "bg-violet-600 text-white"
                              : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                          }`}
                        >
                          {page}
                        </button>
                      ))}
                    </div>
                    <button
                      onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                      disabled={currentPage === totalPages}
                      className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {deleteConfirmation.isOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm"
          onClick={cancelDelete}
        >
          <div
            className="bg-white rounded-2xl shadow-2xl p-6 md:p-8 max-w-md w-full mx-4 animate-scale-in"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-center w-16 h-16 mx-auto mb-4 rounded-full bg-red-100">
              <svg
                width="32"
                height="32"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#DC2626"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            </div>
            <h3 className="text-xl font-semibold text-slate-800 text-center mb-2">
              Delete Patient?
            </h3>
            <p className="text-slate-600 text-center mb-6">
              Are you sure you want to delete this patient? This action cannot be undone.
            </p>
            <div className="flex gap-3">
              <button
                onClick={cancelDelete}
                className="flex-1 px-4 py-3 rounded-xl border border-slate-200 bg-white text-slate-700 font-medium hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                className="flex-1 px-4 py-3 rounded-xl bg-red-600 text-white font-medium hover:bg-red-700 transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Animation styles */}
      <style>{`
        @keyframes scale-in {
          from {
            transform: scale(0.95);
            opacity: 0;
          }
          to {
            transform: scale(1);
            opacity: 1;
          }
        }
        .animate-scale-in {
          animation: scale-in 0.2s ease-out;
        }
      `}</style>
      </div>
    </div>
  );
};

export default PatientListPage;
