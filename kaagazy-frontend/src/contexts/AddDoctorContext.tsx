import React, { createContext, useContext, useState, ReactNode } from "react";

interface AddDoctorContextType {
  isAddDoctorModalOpen: boolean;
  openAddDoctorModal: () => void;
  closeAddDoctorModal: () => void;
}

const AddDoctorContext = createContext<AddDoctorContextType | undefined>(undefined);

export const AddDoctorProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [isAddDoctorModalOpen, setIsAddDoctorModalOpen] = useState(false);

  const openAddDoctorModal = () => setIsAddDoctorModalOpen(true);
  const closeAddDoctorModal = () => setIsAddDoctorModalOpen(false);

  return (
    <AddDoctorContext.Provider
      value={{ isAddDoctorModalOpen, openAddDoctorModal, closeAddDoctorModal }}
    >
      {children}
    </AddDoctorContext.Provider>
  );
};

export const useAddDoctor = () => {
  const context = useContext(AddDoctorContext);
  if (context === undefined) {
    throw new Error("useAddDoctor must be used within an AddDoctorProvider");
  }
  return context;
};
