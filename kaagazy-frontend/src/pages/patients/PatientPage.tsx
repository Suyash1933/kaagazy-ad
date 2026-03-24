import React, { useState, useEffect, useRef, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { fetchAuthSession } from "aws-amplify/auth";
import { DEV_DOCTOR_ID } from "../../constants";
import { PatientAPI, PatientApiError } from "../../services/patient.service";
import type { PatientDbRecord } from "../../schemas/patient.schema";
import { hasFieldChanged } from "../../config/patientFieldMapping";

// Icons
import {
  UserPlusIcon,
  PhoneIcon,
  MailIcon,
  MailIconLarge,
  MessageSquareIcon,
  MapPinIcon,
  PulseIcon,
  PhoneOutlineIcon,
  ChevronDownIcon,
  BasicDetailsIcon,
  ContactInfoIcon,
} from "../../components/icons";

// UI Components
import { NotificationItem } from "../../components/ui/NotificationItem";

// Layout Components
import Sidebar from "../../components/Sidebar";
import AllergiesPanel from "../../components/AllergiesPanel";

const PatientPage: React.FC = () => {
  const { id: patientId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState("personal");
  const [patientData, setPatientData] = useState<PatientDbRecord | null>(null);
  
  // Original data for change tracking
  const [originalData, setOriginalData] = useState<any>(null);

  const [formData, setFormData] = useState({
    title: "",
    name: "",
    first_name: "",
    last_name: "",
    dateOfBirth: "",
    maritalStatus: "",
    bloodGroup: "",
    company: "",
    gender: "",
    occupation: "",
    mobileNumber: "",
    email: "",
    alternateNumber: "",
    address: "",
    city: "",
    state: "",
    pincode: "",
    abhaAddress: "",
    aadhar_number: "",
  });

  const [emergencyContact, setEmergencyContact] = useState({
    name: "",
    relationship: "",
    email: "",
    mobileNumber: "",
    address: "",
    city: "",
    state: "",
    pincode: "",
  });

  const [emergencyContacts, setEmergencyContacts] = useState<Array<{
    id: number;
    name: string;
    relationship: string;
    email: string;
    mobileNumber: string;
    address: string;
    city: string;
    state: string;
    pincode: string;
  }>>([]);

  const [insuranceData, setInsuranceData] = useState({
    provider: "",
    policyNumber: "",
    policyHolderName: "",
    policyExpiryDate: "",
    coverageAmount: "",
  });

  const [medicalConditions, setMedicalConditions] = useState<Array<{
    id: number;
    name: string;
    checked: boolean;
  }>>([]);

  const [currentMedications, setCurrentMedications] = useState("");
  const [previousSurgeries, setPreviousSurgeries] = useState("");
  const [showAddCondition, setShowAddCondition] = useState(false);
  const [newConditionName, setNewConditionName] = useState("");

  const [lifestyleOptions, setLifestyleOptions] = useState<Array<{
    id: number;
    label: string;
    selected: boolean;
  }>>([
    { id: 1, label: "Non-smoker", selected: false },
    { id: 2, label: "Smoker", selected: false },
    { id: 3, label: "Current Smoker", selected: false },
    { id: 4, label: "Occasional Drinker", selected: false },
    { id: 5, label: "Regular Drinker", selected: false },
    { id: 6, label: "Running", selected: false },
    { id: 7, label: "Overweight", selected: false },
    { id: 8, label: "Healthy", selected: false },
    { id: 9, label: "Obese", selected: false },
    { id: 10, label: "Insufficient Sleep", selected: false },
    { id: 11, label: "Good Sleep", selected: false },
    { id: 12, label: "High Stress", selected: false },
  ]);

  const [notifications, setNotifications] = useState({
    paymentReceived: false,
    systemUpdates: false,
    appointmentConfirmations: true,
    appointmentReminders: true,
    prescriptionReady: true,
    paymentReminders: true,
  });

  const [emailSettings, setEmailSettings] = useState({
    frequency: "Instant",
    quietHours: "10 PM - 8 AM",
  });

  const [personalEmailError, setPersonalEmailError] = useState<string>("");
  const [emergencyEmailError, setEmergencyEmailError] = useState<string>("");

  const validateEmail = (email: string): string => {
    if (!email) return ""; // Optional field, no error if empty
    
    if (!email.includes("@")) {
      return "Email must contain '@' symbol";
    }
    
    const parts = email.split("@");
    if (parts.length !== 2 || !parts[0] || !parts[1]) {
      return "Invalid email format";
    }
    
    if (!parts[1].includes(".")) {
      return "Email must contain a domain with '.' (e.g., example.com)";
    }
    
    // Check for valid email format
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email)) {
      return "Invalid email format";
    }
    
    return "";
  };

  const hasFetchedRef = useRef(false);

  const fetchPatientData = useCallback(async () => {
    if (!patientId) {
      console.log("fetchPatientData: No patientId");
      return;
    }

    try {
      console.log("Fetching patient data for ID:", patientId);
      setLoading(true);
      const response = await PatientAPI.getById(patientId);
      console.log("Patient data received:", response);
      
      const data = response;
      setPatientData(data);

      // Store original data for change tracking
      setOriginalData({
        patient: {
          title: data.title,
          first_name: data.first_name,
          last_name: data.last_name,
          date_of_birth: data.date_of_birth,
          gender: data.gender,
          blood_group: data.blood_group,
          marital_status: data.marital_status,
          occupation: data.occupation,
          company: data.company,
        },
        contact: data.contact ? { ...data.contact } : null,
        address: data.address ? { ...data.address } : null,
        insurance: data.insurance ? { ...data.insurance } : null,
        medical_profile: data.medical_profile ? { ...data.medical_profile } : null,
        preferences: data.preferences ? { ...data.preferences } : null,
        emergency_contacts: data.emergency_contacts ? JSON.parse(JSON.stringify(data.emergency_contacts)) : [],
      });

      // Extract nested contact data
      const contactData = data.contact || ({} as Record<string, any>);

      // Extract nested address data
      const addressData = data.address || ({} as Record<string, any>);

      // Set form data with all fields from main object and nested contact/address
      setFormData(prev => ({
        ...prev,
        title: data.title || "",
        name: data.name || `${data.first_name} ${data.last_name}`,
        first_name: data.first_name || "",
        last_name: data.last_name || "",
        dateOfBirth: data.date_of_birth || "",
        maritalStatus: data.marital_status || "",
        bloodGroup: data.blood_group || "",
        company: data.company || "",
        gender: data.gender || "",
        occupation: data.occupation || "",
        mobileNumber: contactData.contact_number?.replace("+91", "") || "",
        email: contactData.email || "",
        alternateNumber: contactData.alternate_contact_number?.replace("+91", "") || "",
        address: addressData.address || "",
        city: addressData.city || "",
        state: addressData.state || "",
        pincode: addressData.pincode || "",
        abhaAddress: contactData.abha_id || "",
        aadhar_number: contactData.aadhar_number || "",
      }));

      // Set insurance data from nested insurance object
      const insuranceObj = data.insurance || {};
      setInsuranceData({
        provider: insuranceObj.provider || "",
        policyNumber: insuranceObj.policy_number || "",
        policyHolderName: insuranceObj.policy_holder_name || "",
        policyExpiryDate: insuranceObj.policy_expiry_date || "",
        coverageAmount: insuranceObj.coverage_amount ? insuranceObj.coverage_amount.toString() : "",
      });

      // Set emergency contacts data from emergency_contacts array
      if (data.emergency_contacts && Array.isArray(data.emergency_contacts) && data.emergency_contacts.length > 0) {
        // Map all emergency contacts for the list with full details
        setEmergencyContacts(data.emergency_contacts.map((contact: any, index: number) => ({
          id: index + 1,
          name: contact.name || "",
          relationship: contact.relationship || "Emergency Contact",
          email: contact.email || "",
          mobileNumber: contact.contact_number?.replace("+91", "") || "",
          address: contact.address || "",
          city: contact.city || "",
          state: contact.state || "",
          pincode: contact.pincode || "",
        })));
        
        // Keep the form empty so user can add new contacts
        setEmergencyContact({
          name: "",
          relationship: "",
          email: "",
          mobileNumber: "",
          address: "",
          city: "",
          state: "",
          pincode: "",
        });
      }

      // Set medical data from medical_profile object
      const medicalProfile = data.medical_profile || {};
      if (medicalProfile.current_medications) {
        setCurrentMedications(medicalProfile.current_medications);
      }
      if (medicalProfile.previous_surgeries) {
        setPreviousSurgeries(medicalProfile.previous_surgeries);
      }

      // Parse and set medical conditions from medical_profile
      if (medicalProfile.medical_conditions) {
        try {
          const conditions = typeof medicalProfile.medical_conditions === 'string' 
            ? JSON.parse(medicalProfile.medical_conditions) 
            : medicalProfile.medical_conditions;
          
          if (Array.isArray(conditions) && conditions.length > 0) {
            // Check if new format: array of objects like [{"headache":"Yes"}]
            if (typeof conditions[0] === 'object' && conditions[0] !== null) {
              const mappedConditions = conditions.flatMap((conditionObj: any, index: number) => {
                return Object.entries(conditionObj).map(([name, status], subIndex) => ({
                  id: index * 100 + subIndex + 1,
                  name: name,
                  checked: status === "Yes",
                }));
              });
              setMedicalConditions(mappedConditions);
            } else {
              // Old format: array of strings like ["headache", "diabetes"]
              const mappedConditions = conditions.map((name: string, index: number) => ({
                id: index + 1,
                name: name,
                checked: true,
              }));
              setMedicalConditions(mappedConditions);
            }
          } else {
            setMedicalConditions([]);
          }
        } catch (e) {
          console.error("Error parsing medical conditions:", e);
          setMedicalConditions([]);
        }
      } else {
        // If null or undefined, set to empty array
        setMedicalConditions([]);
      }

      // Parse and set lifestyle options from medical_profile
      if (medicalProfile.lifestyle_options) {
        try {
          const lifestyle = typeof medicalProfile.lifestyle_options === 'string'
            ? JSON.parse(medicalProfile.lifestyle_options)
            : medicalProfile.lifestyle_options;
          
          // Check if lifestyle is an array (new format)
          if (Array.isArray(lifestyle)) {
            setLifestyleOptions(prev => 
              prev.map(option => ({
                ...option,
                selected: lifestyle.includes(option.label),
              }))
            );
          } else if (typeof lifestyle === 'object' && lifestyle !== null) {
            // Old format: object with smoking, alcohol, exercise keys
            const lifestyleLabels: Record<string, string> = {
              smoking: lifestyle.smoking === "Yes" ? "Smoker" : lifestyle.smoking === "No" ? "Non-smoker" : "",
              alcohol: lifestyle.alcohol === "Yes" ? "Regular Drinker" : lifestyle.alcohol === "Occasional" ? "Occasional Drinker" : "",
              exercise: lifestyle.exercise === "High" ? "Running" : lifestyle.exercise === "Moderate" ? "Healthy" : "",
            };

            setLifestyleOptions(prev => 
              prev.map(option => ({
                ...option,
                selected: Object.values(lifestyleLabels).filter(Boolean).includes(option.label),
              }))
            );
          } else {
            // If lifestyle data exists but is empty, unselect all
            setLifestyleOptions(prev => 
              prev.map(option => ({ ...option, selected: false }))
            );
          }
        } catch (e) {
          console.error("Error parsing lifestyle options:", e);
          setLifestyleOptions(prev => 
            prev.map(option => ({ ...option, selected: false }))
          );
        }
      } else {
        // If null or undefined, ensure all options are unselected
        setLifestyleOptions(prev => 
          prev.map(option => ({ ...option, selected: false }))
        );
      }

      // Set notification preferences from preferences object
      const preferencesObj = data.preferences || {};
      setNotifications({
        paymentReceived: preferencesObj.payment_received === true,
        systemUpdates: preferencesObj.system_updates === true,
        appointmentConfirmations: preferencesObj.appointment_confirmations === true,
        appointmentReminders: preferencesObj.appointment_reminders === true,
        prescriptionReady: preferencesObj.prescription_ready === true,
        paymentReminders: preferencesObj.payment_reminders === true,
      });

      // Set email settings from preferences
      setEmailSettings(prev => ({
        ...prev,
        frequency: preferencesObj.email_frequency || "Instant",
        quietHours: preferencesObj.quiet_hours || "10 PM - 8 AM",
      }));

      toast.success("Patient data loaded successfully");
    } catch (error) {
      console.error("Error fetching patient:", error);
      if (error instanceof PatientApiError) {
        toast.error(error.message);
      } else {
        toast.error("Failed to load patient data");
      }
    } finally {
      setLoading(false);
    }
  }, [patientId]);

  useEffect(() => {
    // Only fetch once per patientId
    if (patientId && !hasFetchedRef.current) {
      console.log("Patient ID from URL:", patientId);
      hasFetchedRef.current = true;
      fetchPatientData();
    } else if (!patientId) {
      console.log("No patient ID found");
      setLoading(false);
    }
  }, [patientId, fetchPatientData]);

  const handleStartVisit = async () => {
    if (!patientId) return;
    let doctorId = DEV_DOCTOR_ID;
    try {
      const session = await fetchAuthSession();
      const sub = session.tokens?.accessToken?.payload?.sub as string | undefined;
      if (sub) doctorId = sub;
    } catch {
      // unauthenticated — fall back to dev constant
    }
    navigate(`/90sdiagnosis?patient_id=${patientId}&doctor_id=${doctorId}`);
  };

  const handleUpdatePatient = async () => {
    if (!patientId || !originalData) return;

    try {
      setSaving(true);

      // Build payload with only changed fields grouped by database tables
      const payload: any = {};

      // === PATIENTS TABLE ===
      const patientChanges: any = {};
      if (hasFieldChanged(originalData.patient?.title, formData.title)) 
        patientChanges.title = formData.title;
      if (hasFieldChanged(originalData.patient?.first_name, formData.first_name)) 
        patientChanges.first_name = formData.first_name;
      if (hasFieldChanged(originalData.patient?.last_name, formData.last_name)) 
        patientChanges.last_name = formData.last_name;
      if (hasFieldChanged(originalData.patient?.date_of_birth, formData.dateOfBirth)) 
        patientChanges.date_of_birth = formData.dateOfBirth;
      if (hasFieldChanged(originalData.patient?.gender, formData.gender)) 
        patientChanges.gender = formData.gender;
      if (hasFieldChanged(originalData.patient?.blood_group, formData.bloodGroup)) 
        patientChanges.blood_group = formData.bloodGroup;
      if (hasFieldChanged(originalData.patient?.marital_status, formData.maritalStatus)) 
        patientChanges.marital_status = formData.maritalStatus;
      if (hasFieldChanged(originalData.patient?.occupation, formData.occupation)) 
        patientChanges.occupation = formData.occupation;
      if (hasFieldChanged(originalData.patient?.company, formData.company)) 
        patientChanges.company = formData.company;
      if (Object.keys(patientChanges).length > 0) payload.patients = patientChanges;

      // === PATIENT_CONTACTS TABLE ===
      const contactChanges: any = {};
      const originalContact = originalData.contact || {};
      const currentMobile = formData.mobileNumber ? `+91${formData.mobileNumber.replace(/^\+91/, '')}` : '';
      if (hasFieldChanged(originalContact.contact_number, currentMobile)) 
        contactChanges.contact_number = currentMobile;
      if (hasFieldChanged(originalContact.email, formData.email)) 
        contactChanges.email = formData.email;
      const currentAltMobile = formData.alternateNumber ? `+91${formData.alternateNumber.replace(/^\+91/, '')}` : '';
      if (hasFieldChanged(originalContact.alternate_contact_number, currentAltMobile)) 
        contactChanges.alternate_contact_number = currentAltMobile;
      if (hasFieldChanged(originalContact.aadhar_number, formData.aadhar_number)) 
        contactChanges.aadhar_number = formData.aadhar_number;
      if (hasFieldChanged(originalContact.abha_id, formData.abhaAddress)) 
        contactChanges.abha_id = formData.abhaAddress;
      if (Object.keys(contactChanges).length > 0) payload.patient_contacts = contactChanges;

      // === PATIENT_ADDRESSES TABLE ===
      const addressChanges: any = {};
      const originalAddress = originalData.address || {};
      if (hasFieldChanged(originalAddress.address, formData.address)) 
        addressChanges.address = formData.address;
      if (hasFieldChanged(originalAddress.city, formData.city)) 
        addressChanges.city = formData.city;
      if (hasFieldChanged(originalAddress.state, formData.state)) 
        addressChanges.state = formData.state;
      if (hasFieldChanged(originalAddress.pincode, formData.pincode)) 
        addressChanges.pincode = formData.pincode;
      if (Object.keys(addressChanges).length > 0) payload.patient_addresses = addressChanges;

      // === INSURANCE TABLE ===
      const insuranceChanges: any = {};
      const originalInsurance = originalData.insurance || {};
      if (hasFieldChanged(originalInsurance.provider, insuranceData.provider)) 
        insuranceChanges.provider = insuranceData.provider;
      if (hasFieldChanged(originalInsurance.policy_number, insuranceData.policyNumber)) 
        insuranceChanges.policy_number = insuranceData.policyNumber;
      if (hasFieldChanged(originalInsurance.policy_holder_name, insuranceData.policyHolderName)) 
        insuranceChanges.policy_holder_name = insuranceData.policyHolderName;
      if (hasFieldChanged(originalInsurance.policy_expiry_date, insuranceData.policyExpiryDate)) 
        insuranceChanges.policy_expiry_date = insuranceData.policyExpiryDate;
      if (hasFieldChanged(originalInsurance.coverage_amount?.toString(), insuranceData.coverageAmount)) 
        insuranceChanges.coverage_amount = insuranceData.coverageAmount;
      if (Object.keys(insuranceChanges).length > 0) payload.insurance = insuranceChanges;

      // === MEDICAL_PROFILES TABLE ===
      const medicalChanges: any = {};
      const originalMedical = originalData.medical_profile || {};
      
      if (hasFieldChanged(originalMedical.current_medications, currentMedications)) 
        medicalChanges.current_medications = currentMedications;
      
      if (hasFieldChanged(originalMedical.previous_surgeries, previousSurgeries)) 
        medicalChanges.previous_surgeries = previousSurgeries;
      
      // Medical conditions (JSON) - send all conditions with Yes/No status
      const currentConditions = medicalConditions.map(c => ({
        [c.name]: c.checked ? "Yes" : "No"
      }));
      
      const originalConditions = originalMedical.medical_conditions 
        ? (typeof originalMedical.medical_conditions === 'string' 
            ? JSON.parse(originalMedical.medical_conditions) 
            : originalMedical.medical_conditions)
        : [];
      
      if (hasFieldChanged(JSON.stringify(originalConditions), JSON.stringify(currentConditions))) {
        medicalChanges.medical_conditions = currentConditions.length > 0 
          ? JSON.stringify(currentConditions) 
          : null;
      }
      
      // Lifestyle options (JSON)
      const selectedLifestyles = lifestyleOptions.filter(opt => opt.selected).map(opt => opt.label);
      
      const originalLifestyle = originalMedical.lifestyle_options
        ? (typeof originalMedical.lifestyle_options === 'string'
            ? JSON.parse(originalMedical.lifestyle_options)
            : originalMedical.lifestyle_options)
        : [];
      
      if (hasFieldChanged(originalLifestyle, selectedLifestyles)) {
        medicalChanges.lifestyle_options = selectedLifestyles.length > 0 
          ? JSON.stringify(selectedLifestyles) 
          : null;
      }
      
      if (Object.keys(medicalChanges).length > 0) payload.medical_profiles = medicalChanges;

      // === PATIENT_PREFERENCES TABLE ===
      const preferencesChanges: any = {};
      const originalPrefs = originalData.preferences || {};
      if (hasFieldChanged(originalPrefs.appointment_confirmations, notifications.appointmentConfirmations)) 
        preferencesChanges.appointment_confirmations = notifications.appointmentConfirmations;
      if (hasFieldChanged(originalPrefs.appointment_reminders, notifications.appointmentReminders)) 
        preferencesChanges.appointment_reminders = notifications.appointmentReminders;
      if (hasFieldChanged(originalPrefs.prescription_ready, notifications.prescriptionReady)) 
        preferencesChanges.prescription_ready = notifications.prescriptionReady;
      if (hasFieldChanged(originalPrefs.payment_received, notifications.paymentReceived)) 
        preferencesChanges.payment_received = notifications.paymentReceived;
      if (hasFieldChanged(originalPrefs.payment_reminders, notifications.paymentReminders)) 
        preferencesChanges.payment_reminders = notifications.paymentReminders;
      if (hasFieldChanged(originalPrefs.system_updates, notifications.systemUpdates)) 
        preferencesChanges.system_updates = notifications.systemUpdates;
      if (hasFieldChanged(originalPrefs.email_frequency, emailSettings.frequency)) 
        preferencesChanges.email_frequency = emailSettings.frequency;
      if (hasFieldChanged(originalPrefs.quiet_hours, emailSettings.quietHours)) 
        preferencesChanges.quiet_hours = emailSettings.quietHours;
      if (Object.keys(preferencesChanges).length > 0) payload.patient_preferences = preferencesChanges;

      // === EMERGENCY_CONTACTS TABLE (Array) ===
      // Send ALL contacts from emergencyContacts list
      const currentEmergency = emergencyContacts.map(contact => ({
        name: contact.name,
        relationship: contact.relationship,
        email: contact.email || undefined,
        contact_number: contact.mobileNumber ? `+91${contact.mobileNumber.replace(/^\+91/, '')}` : undefined,
        address: contact.address || undefined,
        city: contact.city || undefined,
        state: contact.state || undefined,
        pincode: contact.pincode || undefined,
      }));
      
      const originalEmergency = originalData.emergency_contacts || [];
      if (hasFieldChanged(originalEmergency, currentEmergency)) {
        payload.emergency_contacts = currentEmergency;
      }

      // Check if there are any changes
      if (Object.keys(payload).length === 0) {
        toast.info("No changes detected");
        setSaving(false);
        return;
      }

      console.log("Sending partial update payload:", payload);

      // Send PATCH request with only changed fields
      const response = await PatientAPI.update(patientId, payload);
      const updatedPatient = response;
      setPatientData(updatedPatient);
      
      // Update original data with new values
      setOriginalData({
        patient: {
          title: updatedPatient.title,
          first_name: updatedPatient.first_name,
          last_name: updatedPatient.last_name,
          date_of_birth: updatedPatient.date_of_birth,
          gender: updatedPatient.gender,
          blood_group: updatedPatient.blood_group,
          marital_status: updatedPatient.marital_status,
          occupation: updatedPatient.occupation,
          company: updatedPatient.company,
        },
        contact: updatedPatient.contact ? { ...updatedPatient.contact } : null,
        address: updatedPatient.address ? { ...updatedPatient.address } : null,
        insurance: updatedPatient.insurance ? { ...updatedPatient.insurance } : null,
        medical_profile: updatedPatient.medical_profile ? { ...updatedPatient.medical_profile } : null,
        preferences: updatedPatient.preferences ? { ...updatedPatient.preferences } : null,
        emergency_contacts: updatedPatient.emergency_contacts ? JSON.parse(JSON.stringify(updatedPatient.emergency_contacts)) : [],
      });
      
      toast.success(`Patient updated successfully!`);
    } catch (error) {
      console.error("Error updating patient:", error);
      if (error instanceof PatientApiError) {
        toast.error(error.message);
      } else if (error instanceof Error) {
        toast.error(`Failed to update patient: ${error.message}`);
      } else {
        toast.error("An unexpected error occurred. Please try again.");
      }
    } finally {
      setSaving(false);
    }
  };

  const handleInputChange = (field: string, value: string) => {
    setFormData(prev => {
      const updated = { ...prev, [field]: value };
      if (field === "first_name" || field === "last_name") {
        updated.name = `${field === "first_name" ? value : updated.first_name} ${field === "last_name" ? value : updated.last_name}`;
      }
      return updated;
    });
    
    // Validate email on change
    if (field === "email") {
      const error = validateEmail(value);
      setPersonalEmailError(error);
    }
  };

  const handleEmergencyContactChange = (field: string, value: string) => {
    setEmergencyContact(prev => ({ ...prev, [field]: value }));
    
    // Validate email on change
    if (field === "email") {
      const error = validateEmail(value);
      setEmergencyEmailError(error);
    }
  };

  const handleInsuranceChange = (field: string, value: string) => {
    setInsuranceData(prev => ({ ...prev, [field]: value }));
  };

  const toggleMedicalCondition = (id: number) => {
    setMedicalConditions(prev =>
      prev.map(condition =>
        condition.id === id ? { ...condition, checked: !condition.checked } : condition
      )
    );
  };

  const removeMedicalCondition = (id: number) => {
    setMedicalConditions(prev => prev.filter(condition => condition.id !== id));
  };

  const toggleLifestyleOption = (id: number) => {
    setLifestyleOptions(prev =>
      prev.map(option =>
        option.id === id ? { ...option, selected: !option.selected } : option
      )
    );
  };

  const addMedicalCondition = () => {
    if (newConditionName.trim()) {
      setMedicalConditions(prev => [
        ...prev,
        {
          id: Date.now(),
          name: newConditionName.trim(),
          checked: false
        }
      ]);
      setNewConditionName("");
      setShowAddCondition(false);
    }
  };

  const addEmergencyContact = () => {
    // Validate email if provided
    if (emergencyContact.email) {
      const emailValidationError = validateEmail(emergencyContact.email);
      if (emailValidationError) {
        toast.error(emailValidationError);
        return;
      }
    }
    
    // Check for missing required fields
    const missingFields: string[] = [];
    
    if (!emergencyContact.name?.trim()) missingFields.push("Name");
    if (!emergencyContact.relationship?.trim()) missingFields.push("Relationship");
    if (!emergencyContact.email?.trim()) missingFields.push("E-Mail");
    if (!emergencyContact.mobileNumber?.trim()) missingFields.push("Mobile Number");
    if (!emergencyContact.address?.trim()) missingFields.push("Address");
    if (!emergencyContact.city?.trim()) missingFields.push("City");
    if (!emergencyContact.state?.trim()) missingFields.push("State");
    if (!emergencyContact.pincode?.trim()) missingFields.push("Pincode");
    
    if (missingFields.length > 0) {
      const fieldsList = missingFields.join(", ");
      toast.error(`Please fill in: ${fieldsList}`);
      return;
    }
    
    // Add the complete contact to the list
    setEmergencyContacts(prev => [
      ...prev,
      {
        id: Date.now(),
        name: emergencyContact.name,
        relationship: emergencyContact.relationship,
        email: emergencyContact.email,
        mobileNumber: emergencyContact.mobileNumber,
        address: emergencyContact.address,
        city: emergencyContact.city,
        state: emergencyContact.state,
        pincode: emergencyContact.pincode,
      }
    ]);
    
    // Clear the form and error
    setEmergencyContact({
      name: "",
      relationship: "",
      email: "",
      mobileNumber: "",
      address: "",
      city: "",
      state: "",
      pincode: "",
    });
    setEmergencyEmailError("");
    
    toast.success("Emergency contact added");
  };

  const removeEmergencyContact = (id: number) => {
    setEmergencyContacts(prev => prev.filter(contact => contact.id !== id));
  };

  const toggleNotification = (key: keyof typeof notifications) => {
    setNotifications(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const tabs = [
    { id: "personal", label: "Personal Information" },
    { id: "preferences", label: "Preferences" },
    { id: "family", label: "Family Members & Emergency" },
    { id: "insurance", label: "Insurance" },
    { id: "medical", label: "Medical Information" },
    { id: "allergies", label: "Allergies" },
  ];

  if (loading) {
    return (
      <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
        <Sidebar />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-slate-500">Loading patient data...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex gap-3 p-3">
      <Sidebar />

      {/* Main Content */}
      <div className="flex-1 min-w-0 p-2 md:p-4">
        <div className="mx-auto max-w-5xl">
        <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div className="flex items-center gap-2 md:gap-3">
            <div className="text-teal-500">
              <UserPlusIcon />
            </div>
            <div>
              <h1 className="text-base md:text-lg font-semibold text-slate-800">Patient Details</h1>
              <p className="hidden text-sm text-slate-500 sm:block">View and update patient medical record</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 md:gap-4">
            {patientData?.patient_id && (
              <div className="rounded-full border border-teal-200 bg-gradient-to-br from-[#ECFEFF] to-[#EFF6FF] px-3 py-1.5 md:px-4 md:py-2 text-xs md:text-sm font-medium text-slate-600">
                Patient ID: {patientData.display_id ?? patientData.patient_id.slice(0, 8)}
              </div>
            )}
            <button
              onClick={handleStartVisit}
              disabled={!patientId}
              className="rounded-lg px-4 py-2 md:px-5 md:py-2.5 text-xs md:text-sm font-medium text-white disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ background: 'linear-gradient(90deg, #10B981 0%, #22C55E 100%)' }}
            >
              Start Visit
            </button>
            <button
              onClick={handleUpdatePatient}
              disabled={saving}
              className="rounded-lg px-4 py-2 md:px-5 md:py-2.5 text-xs md:text-sm font-medium text-white disabled:opacity-50 disabled:cursor-not-allowed"
              style={{ background: 'linear-gradient(90deg, #00B8DB 0%, #2B7FFF 100%)' }}
            >
              {saving ? "Updating..." : "Update Patient"}
            </button>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
          <div className="flex flex-col gap-6 lg:flex-row lg:gap-8">
            <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start lg:flex-1">
              <div className="flex h-14 w-14 md:h-16 md:w-16 flex-shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#00B8DB] to-[#155DFC] text-lg md:text-xl font-bold text-white border-4 shadow-lg" style={{ borderColor: '#00B8DB' }}>
                {formData.first_name.charAt(0)}{formData.last_name.charAt(0)}
              </div>
              <div className="flex-1 text-center sm:text-left">
                <div className="mb-2 flex flex-wrap items-center justify-center gap-2 sm:justify-start sm:gap-3">
                  <h2 className="text-base md:text-lg font-semibold text-slate-800">{formData.name}</h2>
                  <span className="rounded-full bg-cyan-50 px-2 py-0.5 md:px-3 md:py-1 text-xs font-medium" style={{ color: '#00B8DB' }}>
                    {patientData?.is_active ? "Active" : "Inactive"}
                  </span>
                </div>
                <p className="mb-3 text-xs md:text-sm text-slate-600">
                  {formData.gender} &nbsp;&bull;&nbsp; Blood Group: {formData.bloodGroup || "N/A"}
                </p>
                <div className="flex flex-col gap-2 text-xs md:text-sm text-slate-600 sm:flex-row sm:flex-wrap sm:items-center sm:gap-4">
                  <div className="flex items-center justify-center gap-1.5 sm:justify-start">
                    <span className="text-teal-500"><PhoneIcon /></span>
                    <span>{formData.mobileNumber}</span>
                  </div>
                  <div className="flex items-center justify-center gap-1.5 sm:justify-start">
                    <span className="text-teal-500"><MailIcon /></span>
                    <span>{formData.email || "N/A"}</span>
                  </div>
                  <div className="flex items-start justify-center gap-1.5 sm:justify-start">
                    <span className="text-teal-500 mt-0.5"><MapPinIcon /></span>
                    <span className="text-center sm:text-left">
                      {[
                        formData.address,
                        formData.city,
                        formData.state,
                        formData.pincode
                      ].filter(Boolean).join(', ') || 'N/A'}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div className="lg:flex-1">
              <div
                className="rounded-xl p-3 md:p-4 mb-4"
                style={{
                  background: '#ECFDF5',
                  border: '0.8px solid #B9F8CF'
                }}
              >
                <div className="mb-2 flex items-center gap-2">
                  <span className="text-emerald-500"><PulseIcon /></span>
                  <h3 className="text-sm md:text-base font-semibold text-slate-800">ABHA (Ayushman Bharat Health Account)</h3>
                </div>
                <p className="text-xs md:text-sm" style={{ color: '#008236' }}>
                  Link this patient's ABHA ID to enable seamless health record sharing
                </p>
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">ABHA Address</label>
                <div className="flex flex-col gap-2 sm:flex-row sm:gap-3">
                  <input
                    type="text"
                    value={formData.abhaAddress}
                    onChange={(e) => handleInputChange("abhaAddress", e.target.value)}
                    className="flex-1 rounded-lg border border-slate-200 bg-white px-3 md:px-4 py-2 md:py-2.5 text-sm text-slate-700"
                  />
                  <button className="flex items-center justify-center gap-2 rounded-lg border border-teal-500 px-3 md:px-4 py-2 md:py-2.5 text-xs md:text-sm font-medium text-teal-600 hover:bg-teal-50 whitespace-nowrap">
                    <PulseIcon />
                    <span className="hidden sm:inline">Verify ABHA Account</span>
                    <span className="sm:hidden">Verify</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-4 md:mt-6 flex gap-1 md:gap-2 overflow-x-auto scrollbar-hide" style={{ border: '1px solid #CEFAFE', borderRadius: '10px', padding: '6px', background: 'white' }}>
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-3 md:px-4 py-2 md:py-2.5 text-xs md:text-sm font-medium whitespace-nowrap flex-shrink-0 ${
                activeTab === tab.id
                  ? "text-white"
                  : "text-slate-500 hover:text-slate-700"
              }`}
              style={activeTab === tab.id ? { background: 'linear-gradient(90deg, #003EC8 0%, #2B7FFF 100%)', borderRadius: '10px' } : undefined}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === "personal" && (
          <>
            <div className="mt-4 md:mt-6 flex flex-col gap-4 md:gap-6 lg:flex-row">
              <div className="flex-1 rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
                <div className="mb-4 md:mb-6 flex items-center gap-3">
                  <BasicDetailsIcon />
                  <h3 className="text-sm md:text-base font-semibold text-slate-800">Basic Details</h3>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 md:gap-x-6 gap-y-3 md:gap-y-4">
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">First Name</label>
                    <input
                      type="text"
                      value={formData.first_name}
                      onChange={(e) => handleInputChange("first_name", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Last Name</label>
                    <input
                      type="text"
                      value={formData.last_name}
                      onChange={(e) => handleInputChange("last_name", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                    />
                  </div>

                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">
                      Date of Birth <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="date"
                      value={formData.dateOfBirth}
                      onChange={(e) => handleInputChange("dateOfBirth", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Marital status</label>
                    <div className="relative">
                      <select
                        value={formData.maritalStatus}
                        onChange={(e) => handleInputChange("maritalStatus", e.target.value)}
                        className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                      >
                        <option value="Single">Single</option>
                        <option value="Married">Married</option>
                        <option value="Divorced">Divorced</option>
                        <option value="Widowed">Widowed</option>
                      </select>
                      <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                        <ChevronDownIcon />
                      </div>
                    </div>
                  </div>

                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Blood Group</label>
                    <div className="relative">
                      <select
                        value={formData.bloodGroup}
                        onChange={(e) => handleInputChange("bloodGroup", e.target.value)}
                        className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                      >
                        <option value="">Select blood group</option>
                        <option value="A+">A+</option>
                        <option value="A-">A-</option>
                        <option value="B+">B+</option>
                        <option value="B-">B-</option>
                        <option value="AB+">AB+</option>
                        <option value="AB-">AB-</option>
                        <option value="O+">O+</option>
                        <option value="O-">O-</option>
                      </select>
                      <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                        <ChevronDownIcon />
                      </div>
                    </div>
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Company</label>
                    <input
                      type="text"
                      value={formData.company}
                      onChange={(e) => handleInputChange("company", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                    />
                  </div>

                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">
                      Gender <span className="text-red-500">*</span>
                    </label>
                    <div className="relative">
                      <select
                        value={formData.gender}
                        onChange={(e) => handleInputChange("gender", e.target.value)}
                        className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                      >
                        <option value="">Select gender</option>
                        <option value="Male">Male</option>
                        <option value="Female">Female</option>
                        <option value="Other">Other</option>
                      </select>
                      <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                        <ChevronDownIcon />
                      </div>
                    </div>
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Occupation</label>
                    <input
                      type="text"
                      value={formData.occupation}
                      onChange={(e) => handleInputChange("occupation", e.target.value)}
                      placeholder="Enter occupation"
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                    />
                  </div>
                </div>
              </div>

              <div className="w-full lg:w-72 rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
                <div className="mb-4 md:mb-6 flex items-center gap-3">
                  <ContactInfoIcon />
                  <h3 className="text-sm md:text-base font-semibold text-slate-800">Contact Information</h3>
                </div>

                <div className="space-y-3 md:space-y-4">
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">
                      Mobile Number <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="text"
                      value={formData.mobileNumber}
                      onChange={(e) => handleInputChange("mobileNumber", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 md:py-2.5 text-sm text-slate-700"
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Email ID</label>
                    <input
                      type="email"
                      value={formData.email}
                      onChange={(e) => handleInputChange("email", e.target.value)}
                      className={`w-full rounded-lg border ${personalEmailError ? 'border-red-400' : 'border-slate-200'} bg-white px-3 py-2 md:py-2.5 text-sm text-slate-700`}
                    />
                    {personalEmailError && (
                      <p className="mt-1.5 text-xs text-red-600 flex items-center gap-1">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <circle cx="12" cy="12" r="10"/>
                          <line x1="12" y1="8" x2="12" y2="12"/>
                          <line x1="12" y1="16" x2="12.01" y2="16"/>
                        </svg>
                        {personalEmailError}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="mb-1.5 block text-sm font-medium text-slate-600">Alternate Number</label>
                    <input
                      type="text"
                      value={formData.alternateNumber}
                      onChange={(e) => handleInputChange("alternateNumber", e.target.value)}
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 md:py-2.5 text-sm text-slate-700"
                    />
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-4 md:mt-6 rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
              <div className="mb-4 md:mb-6 flex items-center gap-3">
                <ContactInfoIcon />
                <h3 className="text-sm md:text-base font-semibold text-slate-800">Address</h3>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4">
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Address</label>
                  <input
                    type="text"
                    value={formData.address}
                    onChange={(e) => handleInputChange("address", e.target.value)}
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">City</label>
                  <input
                    type="text"
                    value={formData.city}
                    onChange={(e) => handleInputChange("city", e.target.value)}
                    placeholder="Enter city"
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">State</label>
                  <div className="relative">
                    <select
                      value={formData.state}
                      onChange={(e) => handleInputChange("state", e.target.value)}
                      className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                    >
                      <option value="">Select state</option>
                      <option value="Andhra Pradesh">Andhra Pradesh</option>
                      <option value="Arunachal Pradesh">Arunachal Pradesh</option>
                      <option value="Assam">Assam</option>
                      <option value="Bihar">Bihar</option>
                      <option value="Chhattisgarh">Chhattisgarh</option>
                      <option value="Goa">Goa</option>
                      <option value="Gujarat">Gujarat</option>
                      <option value="Haryana">Haryana</option>
                      <option value="Himachal Pradesh">Himachal Pradesh</option>
                      <option value="Jharkhand">Jharkhand</option>
                      <option value="Karnataka">Karnataka</option>
                      <option value="Kerala">Kerala</option>
                      <option value="Madhya Pradesh">Madhya Pradesh</option>
                      <option value="Maharashtra">Maharashtra</option>
                      <option value="Manipur">Manipur</option>
                      <option value="Meghalaya">Meghalaya</option>
                      <option value="Mizoram">Mizoram</option>
                      <option value="Nagaland">Nagaland</option>
                      <option value="Odisha">Odisha</option>
                      <option value="Punjab">Punjab</option>
                      <option value="Rajasthan">Rajasthan</option>
                      <option value="Sikkim">Sikkim</option>
                      <option value="Tamil Nadu">Tamil Nadu</option>
                      <option value="Telangana">Telangana</option>
                      <option value="Tripura">Tripura</option>
                      <option value="Uttar Pradesh">Uttar Pradesh</option>
                      <option value="Uttarakhand">Uttarakhand</option>
                      <option value="West Bengal">West Bengal</option>
                      <option value="Andaman and Nicobar Islands">Andaman and Nicobar Islands</option>
                      <option value="Chandigarh">Chandigarh</option>
                      <option value="Dadra and Nagar Haveli and Daman and Diu">Dadra and Nagar Haveli and Daman and Diu</option>
                      <option value="Delhi">Delhi</option>
                      <option value="Jammu and Kashmir">Jammu and Kashmir</option>
                      <option value="Ladakh">Ladakh</option>
                      <option value="Lakshadweep">Lakshadweep</option>
                      <option value="Puducherry">Puducherry</option>
                    </select>
                    <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                      <ChevronDownIcon />
                    </div>
                  </div>
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Pincode</label>
                  <input
                    type="text"
                    value={formData.pincode}
                    onChange={(e) => handleInputChange("pincode", e.target.value)}
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                  />
                </div>
              </div>
            </div>
          </>
        )}

        {activeTab === "preferences" && (
          <div className="mt-4 md:mt-8">
            <h2 className="mb-4 md:mb-8 text-lg md:text-xl font-semibold text-slate-800">Notification Settings</h2>

            <div className="flex flex-col gap-4 md:gap-8 lg:flex-row lg:items-start">
              <div className="flex flex-1 flex-col rounded-2xl border border-cyan-100/50 bg-white/60 p-4 md:p-6 shadow-sm">
                <div className="mb-4 md:mb-6 flex items-center gap-3">
                  <div className="flex h-8 w-8 md:h-10 md:w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-500 text-white">
                    <MailIconLarge />
                  </div>
                  <div>
                    <h3 className="text-base md:text-lg font-medium text-slate-800">Email Notifications</h3>
                    <p className="text-xs md:text-sm text-cyan-600">Configure email alerts and updates</p>
                  </div>
                </div>

                <div className="space-y-4">
                  <NotificationItem
                    title="Payment Received"
                    description="Alert when payment is received"
                    enabled={notifications.paymentReceived}
                    onToggle={() => toggleNotification("paymentReceived")}
                  />
                  <NotificationItem
                    title="System Updates"
                    description="Get notified about system updates and maintenance"
                    enabled={notifications.systemUpdates}
                    onToggle={() => toggleNotification("systemUpdates")}
                  />
                </div>

                <div className="mt-auto pt-4 md:pt-6">
                  <div className="flex flex-col gap-3 sm:flex-row sm:gap-4">
                    <div className="flex-1">
                      <label className="mb-1.5 md:mb-2 block text-sm font-medium text-slate-900">Email Frequency</label>
                      <div className="relative">
                        <select
                          value={emailSettings.frequency}
                          onChange={(e) => setEmailSettings(prev => ({ ...prev, frequency: e.target.value }))}
                          className="w-full appearance-none rounded-lg border border-cyan-100 bg-white/50 px-4 py-3 pr-10 text-sm text-slate-900"
                        >
                          <option value="Instant">Instant</option>
                          <option value="Daily">Daily</option>
                          <option value="Weekly">Weekly</option>
                        </select>
                        <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 opacity-50">
                          <ChevronDownIcon />
                        </div>
                      </div>
                    </div>
                    <div className="flex-1">
                      <label className="mb-1.5 md:mb-2 block text-sm font-medium text-slate-900">Quiet Hours</label>
                      <div className="relative">
                        <select
                          value={emailSettings.quietHours}
                          onChange={(e) => setEmailSettings(prev => ({ ...prev, quietHours: e.target.value }))}
                          className="w-full appearance-none rounded-lg border border-cyan-100 bg-white/50 px-4 py-3 pr-10 text-sm text-slate-900"
                        >
                          <option value="10 PM - 8 AM">10 PM - 8 AM</option>
                          <option value="11 PM - 7 AM">11 PM - 7 AM</option>
                          <option value="9 PM - 9 AM">9 PM - 9 AM</option>
                          <option value="None">None</option>
                        </select>
                        <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 opacity-50">
                          <ChevronDownIcon />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="flex-1 rounded-2xl border border-cyan-100/50 bg-white/60 p-4 md:p-6 shadow-sm">
                <div className="mb-4 md:mb-8 flex items-center gap-3">
                  <div className="flex h-8 w-8 md:h-10 md:w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-500 text-white">
                    <MessageSquareIcon />
                  </div>
                  <div>
                    <h3 className="text-base md:text-lg font-medium text-slate-800">SMS Notifications</h3>
                    <p className="text-xs md:text-sm text-cyan-600">Text message alerts</p>
                  </div>
                </div>

                <div className="space-y-4">
                  <NotificationItem
                    title="Appointment Confirmations"
                    description="Send SMS confirmation to patients"
                    enabled={notifications.appointmentConfirmations}
                    onToggle={() => toggleNotification("appointmentConfirmations")}
                  />
                  <NotificationItem
                    title="Appointment Reminders"
                    description="Remind patients 24 hours before appointment"
                    enabled={notifications.appointmentReminders}
                    onToggle={() => toggleNotification("appointmentReminders")}
                  />
                  <NotificationItem
                    title="Prescription Ready"
                    description="Alert when prescription is ready for pickup"
                    enabled={notifications.prescriptionReady}
                    onToggle={() => toggleNotification("prescriptionReady")}
                  />
                  <NotificationItem
                    title="Payment Reminders"
                    description="Send reminders for pending payments"
                    enabled={notifications.paymentReminders}
                    onToggle={() => toggleNotification("paymentReminders")}
                  />
                </div>

                <div
                  className="mt-4 md:mt-6 rounded-xl p-3 md:p-4"
                  style={{
                    background: 'linear-gradient(135deg, #ECFEFF 0%, #EFF6FF 100%)',
                    border: '0.8px solid #A2F4FD'
                  }}
                >
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <span style={{ color: '#007595' }}><PhoneOutlineIcon /></span>
                      <span className="text-xs md:text-sm font-medium" style={{ color: '#007595' }}>SMS Credits Remaining</span>
                    </div>
                    <span className="text-sm md:text-base font-medium" style={{ color: '#007595' }}>2,847 credits</span>
                  </div>
                  <button className="rounded-lg px-3 md:px-4 py-1.5 md:py-2 text-xs md:text-sm font-medium hover:opacity-90 w-full sm:w-auto" style={{ background: 'white', color: '#00B8DB', border: '1px solid #00B8DB' }}>
                    Recharge SMS Credits
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === "family" && (
          <div className="mt-4 md:mt-6 flex flex-col gap-4 md:gap-6 lg:flex-row">
            <div className="flex-1 rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
              <div className="mb-4 md:mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 md:h-12 md:w-12 items-center justify-center rounded-full bg-gradient-to-br from-cyan-400 to-blue-500">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                      <path d="M20 21V19C20 17.9391 19.5786 16.9217 18.8284 16.1716C18.0783 15.4214 17.0609 15 16 15H8C6.93913 15 5.92172 15.4214 5.17157 16.1716C4.42143 16.9217 4 17.9391 4 19V21" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                      <circle cx="12" cy="7" r="4" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  </div>
                  <h3 className="text-base md:text-lg font-semibold text-slate-800">Emergency Contact Details</h3>
                </div>
                <button
                  onClick={addEmergencyContact}
                  className="rounded-lg px-4 md:px-6 py-2 md:py-2.5 text-xs md:text-sm font-medium text-white w-full sm:w-auto"
                  style={{ background: 'linear-gradient(90deg, #00B8DB 0%, #2B7FFF 100%)' }}
                >
                  Add
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 md:gap-x-6 gap-y-3 md:gap-y-4">
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Name <span className="text-red-500">*</span></label>
                  <input
                    type="text"
                    value={emergencyContact.name}
                    onChange={(e) => handleEmergencyContactChange("name", e.target.value)}
                    placeholder="Rajesh Kumar"
                    required
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Address <span className="text-red-500">*</span></label>
                  <input
                    type="text"
                    value={emergencyContact.address}
                    onChange={(e) => handleEmergencyContactChange("address", e.target.value)}
                    placeholder="Street address, Building name"
                    required
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Relationship <span className="text-red-500">*</span></label>
                  <div className="relative">
                    <select
                      value={emergencyContact.relationship}
                      onChange={(e) => handleEmergencyContactChange("relationship", e.target.value)}
                      required
                      className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                      style={{ borderTop: '0.8px solid #CEFAFE' }}
                    >
                      <option value="">Select</option>
                      <option value="Father">Father</option>
                      <option value="Mother">Mother</option>
                      <option value="Spouse">Spouse</option>
                      <option value="Sibling">Sibling</option>
                      <option value="Child">Child</option>
                      <option value="Friend">Friend</option>
                      <option value="Other">Other</option>
                    </select>
                    <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                      <ChevronDownIcon />
                    </div>
                  </div>
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">City <span className="text-red-500">*</span></label>
                  <input
                    type="text"
                    value={emergencyContact.city}
                    onChange={(e) => handleEmergencyContactChange("city", e.target.value)}
                    placeholder="Enter city"
                    required
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">E-Mail <span className="text-red-500">*</span></label>
                  <input
                    type="email"
                    value={emergencyContact.email}
                    onChange={(e) => handleEmergencyContactChange("email", e.target.value)}
                    placeholder="patient@email.com@email.com"
                    required
                    className={`w-full rounded-lg border ${emergencyEmailError ? 'border-red-400' : 'border-slate-200'} bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400`}
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                  {emergencyEmailError && (
                    <p className="mt-1.5 text-xs text-red-600 flex items-center gap-1">
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <circle cx="12" cy="12" r="10"/>
                        <line x1="12" y1="8" x2="12" y2="12"/>
                        <line x1="12" y1="16" x2="12.01" y2="16"/>
                      </svg>
                      {emergencyEmailError}
                    </p>
                  )}
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">State <span className="text-red-500">*</span></label>
                  <div className="relative">
                    <select
                      value={emergencyContact.state}
                      onChange={(e) => handleEmergencyContactChange("state", e.target.value)}
                      required
                      className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                      style={{ borderTop: '0.8px solid #CEFAFE' }}
                    >
                      <option value="">Select state</option>
                      <option value="Andhra Pradesh">Andhra Pradesh</option>
                      <option value="Arunachal Pradesh">Arunachal Pradesh</option>
                      <option value="Assam">Assam</option>
                      <option value="Bihar">Bihar</option>
                      <option value="Chhattisgarh">Chhattisgarh</option>
                      <option value="Goa">Goa</option>
                      <option value="Gujarat">Gujarat</option>
                      <option value="Haryana">Haryana</option>
                      <option value="Himachal Pradesh">Himachal Pradesh</option>
                      <option value="Jharkhand">Jharkhand</option>
                      <option value="Karnataka">Karnataka</option>
                      <option value="Kerala">Kerala</option>
                      <option value="Madhya Pradesh">Madhya Pradesh</option>
                      <option value="Maharashtra">Maharashtra</option>
                      <option value="Manipur">Manipur</option>
                      <option value="Meghalaya">Meghalaya</option>
                      <option value="Mizoram">Mizoram</option>
                      <option value="Nagaland">Nagaland</option>
                      <option value="Odisha">Odisha</option>
                      <option value="Punjab">Punjab</option>
                      <option value="Rajasthan">Rajasthan</option>
                      <option value="Sikkim">Sikkim</option>
                      <option value="Tamil Nadu">Tamil Nadu</option>
                      <option value="Telangana">Telangana</option>
                      <option value="Tripura">Tripura</option>
                      <option value="Uttar Pradesh">Uttar Pradesh</option>
                      <option value="Uttarakhand">Uttarakhand</option>
                      <option value="West Bengal">West Bengal</option>
                      <option value="Andaman and Nicobar Islands">Andaman and Nicobar Islands</option>
                      <option value="Chandigarh">Chandigarh</option>
                      <option value="Dadra and Nagar Haveli and Daman and Diu">Dadra and Nagar Haveli and Daman and Diu</option>
                      <option value="Delhi">Delhi</option>
                      <option value="Jammu and Kashmir">Jammu and Kashmir</option>
                      <option value="Ladakh">Ladakh</option>
                      <option value="Lakshadweep">Lakshadweep</option>
                      <option value="Puducherry">Puducherry</option>
                    </select>
                    <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                      <ChevronDownIcon />
                    </div>
                  </div>
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Mobile Number <span className="text-red-500">*</span></label>
                  <input
                    type="text"
                    value={emergencyContact.mobileNumber}
                    onChange={(e) => handleEmergencyContactChange("mobileNumber", e.target.value)}
                    placeholder="+91 98765 43210"
                    required
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-slate-600">Pincode <span className="text-red-500">*</span></label>
                  <input
                    type="text"
                    value={emergencyContact.pincode}
                    onChange={(e) => handleEmergencyContactChange("pincode", e.target.value)}
                    placeholder="Enter pincode"
                    maxLength={6}
                    required
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                </div>
              </div>
            </div>

            <div className="w-full lg:w-96 rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
              <h3 className="mb-4 md:mb-6 text-base md:text-lg font-semibold text-slate-800">List of Added Contacts</h3>
              
              <div className="space-y-3">
                {emergencyContacts.map((contact) => (
                  <div
                    key={contact.id}
                    className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-4 py-3"
                  >
                    <div>
                      <p className="font-medium text-slate-800">{contact.name}</p>
                      <p className="text-sm text-slate-500">{contact.relationship}</p>
                    </div>
                    <button
                      onClick={() => removeEmergencyContact(contact.id)}
                      className="flex h-6 w-6 items-center justify-center rounded-full border border-slate-300 text-slate-400 hover:border-slate-400 hover:text-slate-600"
                    >
                      <svg width="12" height="12" viewBox="0 0 12 12" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M9 3L3 9M3 3L9 9" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                      </svg>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === "insurance" && (
          <div className="mt-4 md:mt-6 rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
            <div className="mb-4 md:mb-6 flex items-center gap-3">
              <div className="flex h-10 w-10 md:h-12 md:w-12 items-center justify-center rounded-full bg-gradient-to-br from-[#4318FF] to-[#7B61FF]">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" className="md:w-6 md:h-6">
                  <path d="M12 22C12 22 20 18 20 12V5L12 2L4 5V12C4 18 12 22 12 22Z" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M9 12L11 14L15 10" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </div>
              <h3 className="text-base md:text-lg font-semibold text-slate-800">Insurance Information</h3>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-4 md:gap-x-6 gap-y-3 md:gap-y-4">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-600">Insurance Provider</label>
                <div className="relative">
                  <select
                    value={insuranceData.provider}
                    onChange={(e) => handleInsuranceChange("provider", e.target.value)}
                    className="w-full appearance-none rounded-lg border border-slate-200 bg-white px-3 py-2.5 pr-10 text-sm text-slate-700"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  >
                    <option value="">Select provider</option>
                    <option value="ICICI Lombard">ICICI Lombard</option>
                    <option value="HDFC ERGO">HDFC ERGO</option>
                    <option value="Star Health">Star Health</option>
                    <option value="Max Bupa">Max Bupa</option>
                    <option value="Care Health">Care Health</option>
                  </select>
                  <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                    <ChevronDownIcon />
                  </div>
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-600">Policy Number</label>
                <input
                  type="text"
                  value={insuranceData.policyNumber}
                  onChange={(e) => handleInsuranceChange("policyNumber", e.target.value)}
                  placeholder="Enter policy number"
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                  style={{ borderTop: '0.8px solid #CEFAFE' }}
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-600">Policy Holder Name</label>
                <input
                  type="text"
                  value={insuranceData.policyHolderName}
                  onChange={(e) => handleInsuranceChange("policyHolderName", e.target.value)}
                  placeholder="Enter policy holder name"
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                  style={{ borderTop: '0.8px solid #CEFAFE' }}
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-600">Policy Expiry Date</label>
                <input
                  type="date"
                  value={insuranceData.policyExpiryDate}
                  onChange={(e) => handleInsuranceChange("policyExpiryDate", e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700"
                  style={{ borderTop: '0.8px solid #CEFAFE' }}
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-600">Coverage Amount</label>
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-sm text-slate-700">₹</span>
                  <input
                    type="text"
                    value={insuranceData.coverageAmount}
                    onChange={(e) => handleInsuranceChange("coverageAmount", e.target.value)}
                    placeholder="5,00,000"
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 pl-7 text-sm text-slate-700 placeholder:text-slate-400"
                    style={{ borderTop: '0.8px solid #CEFAFE' }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === "medical" && (
          <div className="mt-4 md:mt-6 space-y-4 md:space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
              <div className="mb-4 md:mb-6 flex items-center gap-3">
                <div className="flex h-10 w-10 md:h-12 md:w-12 items-center justify-center rounded-full" style={{ background: '#FF006B' }}>
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M20.84 4.61C20.3292 4.09944 19.7228 3.69541 19.0554 3.42315C18.3879 3.15089 17.6725 3.01563 16.95 3.02501C16.2275 3.01563 15.5121 3.15089 14.8446 3.42315C14.1772 3.69541 13.5708 4.09944 13.06 4.61L12 5.67L10.94 4.61C9.9083 3.57831 8.50903 2.99871 7.05 2.99871C5.59096 2.99871 4.19169 3.57831 3.16 4.61C2.1283 5.64169 1.54871 7.04096 1.54871 8.5C1.54871 9.95903 2.1283 11.3583 3.16 12.39L4.22 13.45L12 21.23L19.78 13.45L20.84 12.39C21.3506 11.8792 21.7546 11.2728 22.0268 10.6054C22.2991 9.93789 22.4344 9.2225 22.425 8.5C22.4344 7.7775 22.2991 7.06211 22.0268 6.39461C21.7546 5.72712 21.3506 5.12076 20.84 4.61Z" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </div>
                <h3 className="text-base md:text-lg font-semibold text-slate-800">Medical Information</h3>
              </div>

              <div className="mb-4 md:mb-6">
                <h4 className="mb-3 md:mb-4 text-sm md:text-base font-semibold text-slate-800">Medical Conditions</h4>
                <div className="space-y-3">
                  <div className="flex flex-wrap gap-3">
                    {showAddCondition ? (
                      <div
                        className="flex items-center gap-2 rounded-lg px-4 py-2 min-w-0 sm:min-w-[200px] md:min-w-[280px]"
                        style={{
                          background: '#FFFFFF',
                          border: '1px solid #CEFAFE',
                          borderRadius: '20px',
                        }}
                      >
                        <input
                          type="text"
                          value={newConditionName}
                          onChange={(e) => setNewConditionName(e.target.value)}
                          onKeyDown={(e) => e.key === 'Enter' && addMedicalCondition()}
                          placeholder="Enter condition name"
                          className="flex-1 bg-transparent text-sm text-slate-700 placeholder:text-slate-400 outline-none"
                          autoFocus
                        />
                        <button
                          onClick={addMedicalCondition}
                          className="flex h-7 w-7 items-center justify-center rounded-full text-white"
                          style={{ background: 'linear-gradient(90deg, #00B8DB 0%, #2B7FFF 100%)' }}
                        >
                          <svg width="12" height="12" viewBox="0 0 12 12" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M10 3L4.5 8.5L2 6" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                          </svg>
                        </button>
                        <button
                          onClick={() => { setShowAddCondition(false); setNewConditionName(""); }}
                          className="flex h-7 w-7 items-center justify-center rounded-full text-slate-500 hover:bg-slate-100"
                        >
                          <svg width="10" height="10" viewBox="0 0 10 10" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M1 1L9 9M1 9L9 1" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
                          </svg>
                        </button>
                      </div>
                    ) : (
                      <button
                        onClick={() => setShowAddCondition(true)}
                        className="flex items-center gap-3 rounded-lg px-4 py-3 text-sm font-medium text-slate-700 hover:bg-slate-50 min-w-0 sm:min-w-[200px] md:min-w-[280px]"
                        style={{
                          background: '#FFFFFF',
                          border: '1px solid #CEFAFE',
                          borderRadius: '20px',
                        }}
                      >
                        <span className="flex h-5 w-5 items-center justify-center">
                          <svg width="12" height="12" viewBox="0 0 12 12" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M6 1V11M1 6H11" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                          </svg>
                        </span>
                        Add New
                      </button>
                    )}
                    {medicalConditions.slice(0, 2).map((condition) => (
                      <div
                        key={condition.id}
                        className="flex items-center justify-between gap-3 rounded-lg px-4 py-3 min-w-0 sm:min-w-[200px] md:min-w-[280px]"
                        style={{
                          background: '#FFFFFF',
                          border: '1px solid #CEFAFE',
                          borderRadius: '20px',
                        }}
                      >
                        <div className="flex items-center gap-3">
                          <input
                            type="checkbox"
                            checked={condition.checked}
                            onChange={() => toggleMedicalCondition(condition.id)}
                            className="h-4 w-4 cursor-pointer rounded border-slate-300"
                          />
                          <span className="text-sm text-slate-700">{condition.name}</span>
                        </div>
                        <button
                          onClick={() => removeMedicalCondition(condition.id)}
                          className="flex h-6 w-6 items-center justify-center rounded-full text-white hover:opacity-80"
                          style={{ background: '#0000009C' }}
                        >
                          <svg width="10" height="10" viewBox="0 0 10 10" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M1 1L9 9M1 9L9 1" stroke="white" strokeWidth="1.5" strokeLinecap="round"/>
                          </svg>
                        </button>
                      </div>
                    ))}
                  </div>
                  <div className="flex flex-wrap gap-3">
                    {medicalConditions.slice(2).map((condition) => (
                      <div
                        key={condition.id}
                        className="flex items-center justify-between gap-3 rounded-lg px-4 py-3 min-w-0 sm:min-w-[200px] md:min-w-[280px]"
                        style={{
                          background: '#FFFFFF',
                          border: '1px solid #CEFAFE',
                          borderRadius: '20px',
                        }}
                      >
                        <div className="flex items-center gap-3">
                          <input
                            type="checkbox"
                            checked={condition.checked}
                            onChange={() => toggleMedicalCondition(condition.id)}
                            className="h-4 w-4 cursor-pointer rounded border-slate-300"
                          />
                          <span className="text-sm text-slate-700">{condition.name}</span>
                        </div>
                        <button
                          onClick={() => removeMedicalCondition(condition.id)}
                          className="flex h-6 w-6 items-center justify-center rounded-full text-white hover:opacity-80"
                          style={{ background: '#0000009C' }}
                        >
                          <svg width="10" height="10" viewBox="0 0 10 10" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path d="M1 1L9 9M1 9L9 1" stroke="white" strokeWidth="1.5" strokeLinecap="round"/>
                          </svg>
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mb-4 md:mb-6">
                <h4 className="mb-2 md:mb-3 text-sm md:text-base font-semibold text-slate-800">Current Medications</h4>
                <textarea
                  value={currentMedications}
                  onChange={(e) => setCurrentMedications(e.target.value)}
                  placeholder="List current medications with dosage"
                  rows={3}
                  className="w-full resize-none rounded-lg bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                  style={{ border: '1px solid #CEFAFE' }}
                />
              </div>

              <div>
                <h4 className="mb-2 md:mb-3 text-sm md:text-base font-semibold text-slate-800">Previous Surgeries</h4>
                <textarea
                  value={previousSurgeries}
                  onChange={(e) => setPreviousSurgeries(e.target.value)}
                  placeholder="List any previous surgeries with dates"
                  rows={3}
                  className="w-full resize-none rounded-lg bg-white px-3 py-2.5 text-sm text-slate-700 placeholder:text-slate-400"
                  style={{ border: '1px solid #CEFAFE' }}
                />
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 md:p-6" style={{ boxShadow: '0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A' }}>
              <div className="mb-4 md:mb-6 flex items-center gap-3">
                <div className="flex h-10 w-10 md:h-12 md:w-12 items-center justify-center rounded-full bg-cyan-500">
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" className="md:w-6 md:h-6">
                    <path d="M22 12H18L15 21L9 3L6 12H2" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </div>
                <h3 className="text-base md:text-lg font-semibold text-slate-800">Lifestyle Information</h3>
              </div>

              <div className="flex flex-wrap gap-3">
                {lifestyleOptions.map((option) => (
                  <button
                    key={option.id}
                    onClick={() => toggleLifestyleOption(option.id)}
                    className="px-3 md:px-6 py-2 md:py-2.5 text-xs md:text-sm font-medium transition-colors"
                    style={{
                      background: option.selected ? '#0051FF' : 'white',
                      color: option.selected ? 'white' : '#64748B',
                      border: option.selected ? 'none' : '1px solid #0051FF',
                      borderRadius: '10px'
                    }}
                  >
                    {option.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}
        {activeTab === "allergies" && (
          <div className="mt-4 md:mt-6">
            <AllergiesPanel patientId={patientId!} />
          </div>
        )}
        </div>
      </div>
    </div>
  );
};

export default PatientPage;
