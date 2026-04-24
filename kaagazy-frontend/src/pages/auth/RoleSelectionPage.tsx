// src/pages/auth/RoleSelectionPage.tsx
import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  getCurrentUser,
  signOut,
} from "aws-amplify/auth";
import AuthLayout from "../../layouts/AuthLayout";
import { OnboardingAPI } from "../../services/onboarding.service";

/* ─── icons ────────────────────────────────────────────────────────────────── */

const BuildingIcon = () => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.5"
    strokeLinecap="round"
    strokeLinejoin="round"
    className="h-6 w-6"
  >
    <path d="M3 22h18" />
    <path d="M5 22V8l7-5 7 5v14" />
    <path d="M9 22v-6h6v6" />
    <path d="M9 11h1.5m3 0H15" />
    <path d="M9 15h1.5m3 0H15" />
  </svg>
);

const StethoscopeIcon = () => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.5"
    strokeLinecap="round"
    strokeLinejoin="round"
    className="h-6 w-6"
  >
    <circle cx="12" cy="7" r="4" />
    <path d="M6 11v2a6 6 0 0 0 6 6h0a6 6 0 0 0 6-6v-2" />
    <path d="M9 7H6a2 2 0 0 0-2 2v2" />
    <path d="M15 7h3a2 2 0 0 1 2 2v2" />
    <circle cx="4" cy="16" r="1.5" />
    <circle cx="20" cy="16" r="1.5" />
  </svg>
);

const ClipboardIcon = () => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.5"
    strokeLinecap="round"
    strokeLinejoin="round"
    className="h-6 w-6"
  >
    <path d="M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2" />
    <rect x="9" y="3" width="6" height="4" rx="2" />
    <path d="M9 12h6" />
    <path d="M9 16h4" />
  </svg>
);

const ArrowRightIcon = () => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    className="h-5 w-5 text-[#0066ff] transition-transform duration-200 group-hover:translate-x-1"
  >
    <path d="M5 12h14M12 5l7 7-7 7" />
  </svg>
);

/* ─── component ─────────────────────────────────────────────────────────────── */

const RoleSelectionPage: React.FC = () => {
  const navigate = useNavigate();

  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /* Verify the user is authenticated and hasn't already set a role */
  useEffect(() => {
    let cancelled = false;

    const check = async () => {
      // Step 1: Must be signed in — redirect to /login if not.
      try {
        await getCurrentUser();
      } catch {
        if (!cancelled) navigate("/login", { replace: true });
        return;
      }

      // Step 2: Check if role already set. Failure here means we stay on this
      // page so the user can select their role — never redirect back to /login.
      try {
        const { role } = await OnboardingAPI.getMe();
        if (cancelled) return;
        if (role) {
          navigate("/onboarding/clinic-details", { replace: true });
          return;
        }
      } catch {
        // getMe() failed — user is authenticated, show the role picker anyway.
      }

      if (!cancelled) setIsLoading(false);
    };

    check();
    return () => {
      cancelled = true;
    };
  }, [navigate]);

  const handleSelectRole = async (role: "Admin" | "Doctor") => {
    setIsSubmitting(true);
    setError(null);
    try {
      await OnboardingAPI.setRole(role);
      navigate("/onboarding/clinic-details", { replace: true });
    } catch (err: any) {
      setError(err?.message || "Failed to set role. Please try again.");
      setIsSubmitting(false);
    }
  };

  const handleSignOut = async () => {
    await signOut();
    navigate("/login", { replace: true });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-white">
        <div className="text-sm text-slate-400">Loading…</div>
      </div>
    );
  }

  return (
    <AuthLayout
      title="What's your role?"
      subtitle="Choose how you'll use Kaagazy EMR. We'll personalise your workspace accordingly."
      heroTitleLine1="Your role,"
      heroTitleLine2="your workspace"
    >
      <div className="space-y-3">
        {/* ── Admin card (active) ── */}
        <button
          type="button"
          onClick={() => handleSelectRole("Admin")}
          disabled={isSubmitting}
          className="group w-full rounded-2xl border-2 border-[#0066ff] bg-white p-5 text-left transition-all duration-200 hover:bg-blue-50/40 hover:shadow-md disabled:cursor-wait disabled:opacity-60"
        >
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-blue-100 text-[#0066ff]">
              <BuildingIcon />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <span className="text-base font-semibold text-slate-900">
                  {isSubmitting ? "Setting up…" : "Clinic Admin"}
                </span>
                <ArrowRightIcon />
              </div>
              <p className="mt-0.5 text-sm text-slate-500">
                Create and manage your clinic, staff, and patient records.
              </p>
            </div>
          </div>
        </button>

        {/* ── Doctor card ── */}
        <button
          type="button"
          onClick={() => handleSelectRole("Doctor")}
          disabled={isSubmitting}
          className="group w-full rounded-2xl border-2 border-[#0066ff] bg-white p-5 text-left transition-all duration-200 hover:bg-blue-50/40 hover:shadow-md disabled:cursor-wait disabled:opacity-60"
        >
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-blue-100 text-[#0066ff]">
              <StethoscopeIcon />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-2">
                <span className="text-base font-semibold text-slate-900">
                  {isSubmitting ? "Setting up…" : "Doctor"}
                </span>
                <ArrowRightIcon />
              </div>
              <p className="mt-0.5 text-sm text-slate-500">
                Manage appointments, consultations and prescriptions.
              </p>
            </div>
          </div>
        </button>

        {/* ── Receptionist card (coming soon) ── */}
        <div className="relative w-full rounded-2xl border border-slate-200 bg-slate-50 p-5">
          <span className="absolute right-4 top-4 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-700">
            Coming soon
          </span>
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-slate-400">
              <ClipboardIcon />
            </div>
            <div className="flex-1 min-w-0 pr-24">
              <p className="text-base font-semibold text-slate-400">Receptionist</p>
              <p className="mt-0.5 text-sm text-slate-400">
                Handle front desk, appointments, and patient check-ins.
              </p>
            </div>
          </div>
        </div>

        {/* Error */}
        {error && (
          <p className="text-sm text-red-600 bg-red-50 border border-red-100 rounded-lg px-4 py-3">
            {error}
          </p>
        )}

        {/* Sign out */}
        <p className="pt-2 text-sm text-slate-500">
          Wrong account?{" "}
          <button
            type="button"
            onClick={handleSignOut}
            className="font-medium text-[#0066cc] hover:underline"
          >
            Sign out
          </button>
        </p>
      </div>
    </AuthLayout>
  );
};

export default RoleSelectionPage;
