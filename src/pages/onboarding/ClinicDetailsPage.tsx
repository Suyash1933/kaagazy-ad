import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import KaagazyLogo from "../../assets/kaagazy-full.png";
import SwasthiqSub from "../../assets/swasthiq-sub.png";
import { OnboardingAPI } from "../../services/onboarding.service";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

interface ClinicDetails {
  clinicName: string;
  companySize: string;
  location: string;
  website: string;
}

interface ValidationErrors {
  companySize?: string;
  website?: string;
}

/* ------------------------------------------------------------------ */
/*  Page component                                                     */
/* ------------------------------------------------------------------ */

const ClinicDetailsPage: React.FC = () => {
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isEditMode, setIsEditMode] = useState(false);
  const [validationErrors, setValidationErrors] = useState<ValidationErrors>({});

  const [details, setDetails] = useState<ClinicDetails>({
    clinicName: "",
    companySize: "",
    location: "",
    website: "",
  });

  // On mount, check if the user already has a clinic and pre-fill the form.
  useEffect(() => {
    const loadExistingClinic = async () => {
      try {
        const status = await OnboardingAPI.getStatus();
        if (status.clinic_id) {
          const clinic = await OnboardingAPI.getClinic();
          setDetails({
            clinicName: clinic.name,
            companySize: clinic.company_size ?? "",
            location: clinic.location,
            website: clinic.website ?? "",
          });
          setIsEditMode(true);
        }
      } catch {
        // No existing clinic or fetch failed — show empty form.
      } finally {
        setLoading(false);
      }
    };

    loadExistingClinic();
  }, []);

  const updateField = <K extends keyof ClinicDetails>(
    key: K,
    value: ClinicDetails[K]
  ) => {
    setDetails((prev) => ({ ...prev, [key]: value }));
    
    // Clear validation error for this field when user starts typing
    if (validationErrors[key as keyof ValidationErrors]) {
      setValidationErrors((prev) => ({ ...prev, [key]: undefined }));
    }
  };

  const validateCompanySize = (value: string): string | undefined => {
    if (!value.trim()) return undefined; // Required validation handled separately
    if (!/^\d+$/.test(value)) {
      return "Company size must be a number";
    }
    return undefined;
  };

  const validateWebsite = (value: string): string | undefined => {
    if (!value.trim()) return undefined; // Optional field
    const urlPattern = /^(https?:\/\/)?(www\.)?[a-zA-Z0-9-]+(\.[a-zA-Z]{2,})+(\/.*)?$/;
    if (!urlPattern.test(value)) {
      return "Please enter a valid website URL";
    }
    return undefined;
  };

  const handleNext = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);

    if (!details.clinicName.trim()) {
      setError("Please enter your clinic name.");
      return;
    }
    if (!details.companySize.trim()) {
      setError("Please enter the company size.");
      return;
    }
    if (!details.location.trim()) {
      setError("Please enter the location.");
      return;
    }

    // Validate company size and website format
    const companySizeError = validateCompanySize(details.companySize);
    const websiteError = validateWebsite(details.website);
    
    if (companySizeError || websiteError) {
      setValidationErrors({
        companySize: companySizeError,
        website: websiteError,
      });
      return;
    }

    setSaving(true);
    try {
      const payload = {
        name: details.clinicName.trim(),
        location: details.location.trim(),
        company_size: details.companySize.trim() || undefined,
        website: details.website.trim() || undefined,
      };

      if (isEditMode) {
        await OnboardingAPI.updateClinic(payload);
      } else {
        await OnboardingAPI.saveClinic(payload);
      }

      navigate("/onboarding/documents");
    } catch (err: any) {
      setError(err?.message || "Something went wrong. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F5F5F7]">
        <div className="text-sm text-slate-500">Loading your clinic details…</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex">
      {/* ───── Left panel (40%) ───── */}
      <div
        className="hidden md:flex w-[40%] min-h-screen flex-col relative"
        style={{
          background:
            "linear-gradient(180deg, #6366f1 0%, #007cf0 30%, #00b3ff 60%, #00dfd8 100%)",
        }}
      >
        {/* Branding */}
        <div className="absolute top-8 left-8 lg:left-10 flex flex-col gap-1">
          <img
            src={KaagazyLogo}
            alt="Kaagazy"
            className="h-10 lg:h-12 object-contain drop-shadow-md"
          />
          <img
            src={SwasthiqSub}
            alt="By SwasthiQ"
            className="h-3 lg:h-3.5 object-contain opacity-90"
          />
        </div>

        {/* Hero text */}
        <div className="flex-1 flex flex-col justify-center px-8 lg:px-10 text-white">
          <h1 className="text-[40px] lg:text-[48px] font-bold leading-[1.1] tracking-tight">
            {isEditMode ? "Update Your\nClinic Info" : "Let's see What\nDo You Do?"}
          </h1>
        </div>
      </div>

      {/* ───── Right panel (60%) ───── */}
      <div className="flex flex-col w-full md:w-[60%] bg-white overflow-y-auto">
        <div className="flex-1 flex flex-col justify-center px-6 sm:px-10 md:px-16 lg:px-24 py-8 sm:py-12 max-w-[700px]">
          {/* Mobile-only branding */}
          <div className="md:hidden mb-8">
            <div className="flex flex-col gap-1 mb-6">
              <img
                src={KaagazyLogo}
                alt="Kaagazy"
                className="h-8 object-contain object-left"
              />
              <img
                src={SwasthiqSub}
                alt="By SwasthiQ"
                className="h-2.5 object-contain object-left opacity-90"
              />
            </div>
          </div>

          {/* Heading */}
          <h2 className="text-2xl sm:text-3xl md:text-[36px] font-bold text-slate-900 mb-2 leading-tight">
            {isEditMode ? "Update Clinic Details" : "What Do You Do?"}
          </h2>
          {isEditMode && (
            <p className="text-sm text-slate-500 mb-8">
              Your clinic details are shown below. You can update them before continuing.
            </p>
          )}
          {!isEditMode && <div className="mb-8" />}

          {/* Form */}
          <form onSubmit={handleNext} className="space-y-4 sm:space-y-5">
            {/* Clinic name */}
            <div className="relative rounded-xl border border-slate-200 bg-white px-4 py-3.5 sm:py-4 focus-within:border-blue-400 transition-colors">
              <input
                type="text"
                value={details.clinicName}
                onChange={(e) => updateField("clinicName", e.target.value)}
                className="w-full border-none bg-transparent text-sm sm:text-base text-slate-900 outline-none placeholder-slate-400 pr-4"
                placeholder="HealthCare Plus Clinic"
              />
              <span className="absolute top-3.5 sm:top-4 right-4 text-red-500 text-sm">*</span>
            </div>

            {/* Company Size + Location row */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 sm:gap-5">
              <div>
                <div className={`relative rounded-xl border ${validationErrors.companySize ? 'border-red-300' : 'border-slate-200'} bg-white px-4 py-3.5 sm:py-4 focus-within:border-blue-400 transition-colors`}>
                  <input
                    type="text"
                    value={details.companySize}
                    onChange={(e) => updateField("companySize", e.target.value)}
                    className="w-full border-none bg-transparent text-sm sm:text-base text-slate-900 outline-none placeholder-slate-400 pr-4"
                    placeholder="Company Size"
                  />
                  <span className="absolute top-3.5 sm:top-4 right-4 text-red-500 text-sm">*</span>
                </div>
                {validationErrors.companySize && (
                  <p className="mt-1.5 text-xs text-red-600">{validationErrors.companySize}</p>
                )}
              </div>
              <div className="relative rounded-xl border border-slate-200 bg-white px-4 py-3.5 sm:py-4 focus-within:border-blue-400 transition-colors">
                <input
                  type="text"
                  value={details.location}
                  onChange={(e) => updateField("location", e.target.value)}
                  className="w-full border-none bg-transparent text-sm sm:text-base text-slate-900 outline-none placeholder-slate-400 pr-4"
                  placeholder="Location"
                />
                <span className="absolute top-3.5 sm:top-4 right-4 text-red-500 text-sm">*</span>
              </div>
            </div>

            {/* Website */}
            <div>
              <div className={`rounded-xl border ${validationErrors.website ? 'border-red-300' : 'border-slate-200'} bg-white px-4 py-3.5 sm:py-4 focus-within:border-blue-400 transition-colors`}>
                <input
                  type="text"
                  value={details.website}
                  onChange={(e) => updateField("website", e.target.value)}
                  className="w-full border-none bg-transparent text-sm sm:text-base text-slate-900 outline-none placeholder-slate-400"
                  placeholder="Website *optional"
                />
              </div>
              {validationErrors.website && (
                <p className="mt-1.5 text-xs text-red-600">{validationErrors.website}</p>
              )}
            </div>

            {/* Error */}
            {error && (
              <p className="text-xs sm:text-sm text-red-600 bg-red-50 border border-red-100 rounded-xl px-4 py-3">
                {error}
              </p>
            )}

            {/* Next button */}
            <div className="pt-4 sm:pt-6">
              <button
                type="submit"
                disabled={saving}
                className="rounded-full bg-[#0066ff] px-8 sm:px-10 py-2.5 sm:py-3 text-sm sm:text-base font-medium text-white shadow-sm hover:bg-[#0051cc] transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {saving ? "Saving..." : "Next"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default ClinicDetailsPage;
