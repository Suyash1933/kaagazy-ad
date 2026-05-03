import React, { createContext, useContext, useState, ReactNode } from "react";

interface AddPatientContextType {
  isAddPatientModalOpen: boolean;
  openAddPatientModal: () => void;
  closeAddPatientModal: () => void;
}

const AddPatientContext = createContext<AddPatientContextType | undefined>(undefined);

export const AddPatientProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [isAddPatientModalOpen, setIsAddPatientModalOpen] = useState(false);

  const openAddPatientModal = () => setIsAddPatientModalOpen(true);
  const closeAddPatientModal = () => setIsAddPatientModalOpen(false);

  return (
    <AddPatientContext.Provider value={{ isAddPatientModalOpen, openAddPatientModal, closeAddPatientModal }}>
      {children}
    </AddPatientContext.Provider>
  );
};

export const useAddPatient = () => {
  const context = useContext(AddPatientContext);
  if (context === undefined) {
    throw new Error("useAddPatient must be used within an AddPatientProvider");
  }
  return context;
};
