import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchAuthSession } from "aws-amplify/auth";
import AuthLayout from "../../layouts/AuthLayout";

type Step = "who" | "what";

interface OnboardingProfile {
  fullName: string;
  role: "Doctor" | "Owner" | "Reception" | "Other";
  clinicName: string;
  speciality: string;
  opdVolumeBand: "lt20" | "20to50" | "50to100" | "gt100";
}

const OnboardingPage: React.FC = () => {
  const navigate = useNavigate();

  const [step, setStep] = useState<Step>("who");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [profile, setProfile] = useState<OnboardingProfile>({
    fullName: "",
    role: "Doctor",
    clinicName: "",
    speciality: "",
    opdVolumeBand: "lt20",
  });

  // Prefill from Cognito if possible
  useEffect(() => {
    let cancelled = false;

    const loadAttributes = async () => {
      try {
        const session = await fetchAuthSession();
        const claims = session.tokens?.idToken?.payload;

        if (cancelled) return;

        const fullName = (claims?.name as string | undefined) ?? "";
        const email = (claims?.email as string | undefined) ?? "";
        const roleAttr = claims?.["custom:role"] as string | undefined;

        setProfile(prev => ({
          ...prev,
          fullName: fullName || prev.fullName || email || "",
          role:
            roleAttr === "Owner" ||
            roleAttr === "Reception" ||
            roleAttr === "Other"
              ? (roleAttr as OnboardingProfile["role"])
              : "Doctor",
        }));
      } catch (err) {
        console.error("Error loading user attributes for onboarding", err);
        // Non-fatal, user can still fill manually
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    loadAttributes();

    return () => {
      cancelled = true;
    };
  }, []);

  const updateField = <K extends keyof OnboardingProfile>(
    key: K,
    value: OnboardingProfile[K]
  ) => {
    setProfile(prev => ({ ...prev, [key]: value }));
  };

  const handleNextFromWho = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!profile.fullName.trim()) {
      setError("Please enter your full name.");
      return;
    }

    setStep("what");
  };

  const handleSubmitWhat = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!profile.clinicName.trim()) {
      setError("Please enter your clinic name.");
      return;
    }

    if (!profile.speciality.trim()) {
      setError("Please enter your primary speciality.");
      return;
    }

    setSaving(true);
    try {
      // Persist profile locally for now
      const storedProfile = {
        fullName: profile.fullName.trim(),
        role: profile.role,
        clinicName: profile.clinicName.trim(),
        speciality: profile.speciality.trim(),
        opdVolumeBand: profile.opdVolumeBand,
      };
      localStorage.setItem(
        "kaagazy_profile",
        JSON.stringify(storedProfile)
      );

      // Mark onboarding as complete locally (keyed by user ID)
      // Will move to backend users table later
      const { getCurrentUser } = await import("aws-amplify/auth");
      const user = await getCurrentUser();
      localStorage.setItem(`kaagazy_onboarding_complete_${user.userId}`, "true");

      navigate("/dashboard", { replace: true });
    } catch (err: any) {
      console.error("Error saving onboarding profile", err);
      const message =
        err?.message ||
        "We could not save your profile. Please try again.";
      setError(message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-slate-50 text-xs text-slate-500">
        Preparing your onboarding...
      </div>
    );
  }

  if (step === "who") {
    return (
      <AuthLayout
        title="Tell us about you"
        subtitle="We will tune Kaagazy to match your role in the clinic."
        heroTitleLine1="Who are you?"
        heroTitleLine2="Help us personalise your EMR"
      >
        <form onSubmit={handleNextFromWho} className="space-y-4">
          <div>
            <label className="block text-[11px] font-medium text-slate-600">
              Full name
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <input
                type="text"
                value={profile.fullName}
                onChange={e => updateField("fullName", e.target.value)}
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
                placeholder="Enter your full name"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-600">
              Your role in the clinic
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <select
                value={profile.role}
                onChange={e =>
                  updateField(
                    "role",
                    e.target.value as OnboardingProfile["role"]
                  )
                }
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none"
              >
                <option value="Doctor">Doctor</option>
                <option value="Owner">Clinic owner</option>
                <option value="Reception">Reception / Front desk</option>
                <option value="Other">Other</option>
              </select>
            </div>
          </div>

          {error && (
            <p className="text-[11px] text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
              {error}
            </p>
          )}

          <button
            type="submit"
            className="mt-1 w-32 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc]"
          >
            Next
          </button>
        </form>
      </AuthLayout>
    );
  }

  // step === "what"
  return (
    <AuthLayout
      title="Tell us about your practice"
      subtitle="We use this to set sensible defaults for queue and OPD workflows."
      heroTitleLine1="What do you do?"
      heroTitleLine2="Understand your clinic context"
    >
      <form onSubmit={handleSubmitWhat} className="space-y-4">
        <div>
          <label className="block text-[11px] font-medium text-slate-600">
            Clinic / hospital name
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <input
              type="text"
              value={profile.clinicName}
              onChange={e => updateField("clinicName", e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your clinic or hospital name"
            />
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-slate-600">
            Primary speciality
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <input
              type="text"
              value={profile.speciality}
              onChange={e => updateField("speciality", e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="e.g. General Medicine, Pediatrics, Orthopedics"
            />
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-slate-600">
            Typical OPD volume per day
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <select
              value={profile.opdVolumeBand}
              onChange={e =>
                updateField(
                  "opdVolumeBand",
                  e.target.value as OnboardingProfile["opdVolumeBand"]
                )
              }
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none"
            >
              <option value="lt20">Less than 20 patients</option>
              <option value="20to50">20 – 50 patients</option>
              <option value="50to100">50 – 100 patients</option>
              <option value="gt100">More than 100 patients</option>
            </select>
          </div>
        </div>

        {error && (
          <p className="text-[11px] text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={saving}
          className="mt-1 w-32 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {saving ? "Saving..." : "Finish"}
        </button>
      </form>
    </AuthLayout>
  );
};

export default OnboardingPage;
