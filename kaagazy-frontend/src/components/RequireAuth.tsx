// src/components/RequireAuth.tsx
import React, { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser } from "aws-amplify/auth";
import { OnboardingAPI } from "../services/onboarding.service";

/**
 * Ordered list of onboarding steps.
 * Index 0 is the first step, last index is the last step before completion.
 */
const STEP_ORDER = [
  "clinic_details_pending",
  "documents_pending",
  "email_verification_pending",
] as const;

/** Maps each onboarding status to its route. */
const STATUS_TO_ROUTE: Record<string, string> = {
  clinic_details_pending: "/onboarding/clinic-details",
  documents_pending: "/onboarding/documents",
  email_verification_pending: "/onboarding/email-verification",
};

/** Maps each onboarding route to its status key (reverse of STATUS_TO_ROUTE). */
const ROUTE_TO_STATUS: Record<string, string> = {
  "/onboarding/clinic-details": "clinic_details_pending",
  "/onboarding/documents": "documents_pending",
  "/onboarding/email-verification": "email_verification_pending",
};

const RequireAuth: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const [authorized, setAuthorized] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setAuthorized(false);

    const check = async () => {
      // Step 1: Verify the user is authenticated.
      try {
        await getCurrentUser();
      } catch {
        if (!cancelled) {
          navigate("/login", { replace: true });
        }
        return;
      }

      // Step 2: Check the user has selected a role (DB is authoritative).
      try {
        const { role } = await OnboardingAPI.getMe();
        if (!role) {
          if (!cancelled) navigate("/auth/role", { replace: true });
          return;
        }
      } catch {
        if (!cancelled) navigate("/auth/role", { replace: true });
        return;
      }

      let onboardingStatus: string;
      try {
        const { onboarding_status } = await OnboardingAPI.getStatus();
        onboardingStatus = onboarding_status;
      } catch {
        // User not yet in DB — start from the first onboarding step.
        onboardingStatus = "clinic_details_pending";
      }

      if (cancelled) return;

      const isOnboardingRoute = location.pathname.startsWith("/onboarding");

      // Step 4: Onboarding complete — only allow dashboard.
      if (onboardingStatus === "completed") {
        if (isOnboardingRoute) {
          navigate("/dashboard", { replace: true });
          return;
        }
        setAuthorized(true);
        return;
      }

      // Step 5: Onboarding not complete — block dashboard access.
      if (!isOnboardingRoute) {
        const pendingRoute =
          STATUS_TO_ROUTE[onboardingStatus] ?? "/onboarding/clinic-details";
        navigate(pendingRoute, { replace: true });
        return;
      }

      // Step 6: On an onboarding route — block access to future steps.
      const routeStatus = ROUTE_TO_STATUS[location.pathname];
      if (routeStatus) {
        const userStepIndex = STEP_ORDER.indexOf(
          onboardingStatus as (typeof STEP_ORDER)[number]
        );
        const routeStepIndex = STEP_ORDER.indexOf(
          routeStatus as (typeof STEP_ORDER)[number]
        );

        if (routeStepIndex > userStepIndex) {
          // User is trying to jump ahead — redirect to their current pending step.
          const pendingRoute =
            STATUS_TO_ROUTE[onboardingStatus] ?? "/onboarding/clinic-details";
          navigate(pendingRoute, { replace: true });
          return;
        }
      }

      // Authenticated, onboarding in progress, on a valid step — allow.
      setAuthorized(true);
    };

    check();

    return () => {
      cancelled = true;
    };
  }, [location.pathname, navigate]);

  if (!authorized) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F5F5F7]">
        <div className="text-sm text-slate-500">Checking session…</div>
      </div>
    );
  }

  return <Outlet />;
};

export default RequireAuth;
