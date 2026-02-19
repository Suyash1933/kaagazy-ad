import React, { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser } from "aws-amplify/auth";
import { OnboardingAPI } from "../services/onboarding.service";

type RequireAuthProps = {
  children: React.ReactNode;
};

const ONBOARDING_ROUTES: Record<string, string> = {
  profile_pending: "/onboarding/clinic-details", // Skip profile step, go to clinic
  clinic_details_pending: "/onboarding/clinic-details",
  email_verification_pending: "/onboarding/email-verification",
  documents_pending: "/onboarding/documents",
};

const RequireAuth: React.FC<RequireAuthProps> = ({ children }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const [checking, setChecking] = useState(true);
  const [allowed, setAllowed] = useState(false);

  useEffect(() => {
    let cancelled = false;

    const checkAuthAndOnboarding = async () => {
      try {
        await getCurrentUser();

        const isOnboardingPath = location.pathname.startsWith("/onboarding");

        let onboardingStatus: string;
        try {
          const status = await OnboardingAPI.getStatus();
          onboardingStatus = status.onboarding_status;
        } catch {
          // User not in DB yet — treat as first onboarding step
          onboardingStatus = "clinic_details_pending";
        }

        if (cancelled) return;

        if (onboardingStatus === "completed") {
          if (isOnboardingPath) {
            navigate("/dashboard", { replace: true });
            return;
          }
          setAllowed(true);
          return;
        }

        // Not completed — determine the correct onboarding route
        const targetRoute =
          ONBOARDING_ROUTES[onboardingStatus] || "/onboarding/clinic-details";

        // If already on an onboarding path, allow it (no redirect loop)
        // But enforce correct step if trying to access deep step without completing previous?
        // For simplicity: if on ANY onboarding path, just allow, EXCEPT if status dictates otherwise?
        // Let's just redirect to targetRoute if explicitly needed.

        // If we are on an onboarding path, we are generally OK, unless it's the WRONG one.
        // But preventing loops is key.
        if (isOnboardingPath) {
          // Optional: stricter checking could go here
          setAllowed(true);
          return;
        }

        // Otherwise redirect to the correct onboarding step
        navigate(targetRoute, { replace: true });
      } catch {
        if (!cancelled) {
          navigate("/login", { replace: true });
        }
      } finally {
        if (!cancelled) {
          setChecking(false);
        }
      }
    };

    checkAuthAndOnboarding();

    return () => {
      cancelled = true;
    };
  }, [navigate, location.pathname]);

  if (checking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F5F5F7]">
        <div className="text-sm text-slate-500">Checking session...</div>
      </div>
    );
  }

  if (!allowed) return null;

  return <>{children}</>;
};

export default RequireAuth;
