// src/components/RequireAuth.tsx
import React, { useEffect, useRef, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser, signOut } from "aws-amplify/auth";
import { OnboardingAPI, OnboardingApiError } from "../services/onboarding.service";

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
  const [authError, setAuthError] = useState<string | null>(null);
  /**
   * Incrementing this causes the useEffect to re-run without changing the
   * URL, which is the correct way to trigger a retry from the error screen.
   */
  const [retryCount, setRetryCount] = useState(0);
  /**
   * Gate flag (ref, not state) to prevent concurrent checks when navigate()
   * inside the effect causes a re-render before the current check finishes.
   */
  const checkingRef = useRef(false);

  useEffect(() => {
    if (checkingRef.current) return;

    let cancelled = false;
    checkingRef.current = true;
    setAuthorized(false);
    setAuthError(null);

    const check = async () => {
      // Step 1: Verify the user is authenticated.
      try {
        await getCurrentUser();
      } catch {
        checkingRef.current = false;
        if (!cancelled) navigate("/login", { replace: true });
        return;
      }

      // Step 2: Check the user has selected a role (DB is authoritative).
      try {
        const { role } = await OnboardingAPI.getMe();
        if (!role) {
          checkingRef.current = false;
          if (!cancelled) navigate("/auth/role", { replace: true });
          return;
        }
      } catch (err) {
        checkingRef.current = false;
        if (cancelled) return;
        const status = err instanceof OnboardingApiError ? err.statusCode : 0;
        if (status === 401 || status === 403 || status === 404) {
          // 401/403: token invalid or forbidden; 404: user not yet in DB.
          // Both cases mean we can't confirm a role — send to role selection.
          navigate("/auth/role", { replace: true });
        } else {
          // Network failure or 5xx — do not silently redirect. Surfacing this
          // prevents a transient server error from resetting the user's role.
          console.error("RequireAuth: getMe() failed", err);
          setAuthError(
            "Unable to reach the server. Please check your connection and try again."
          );
        }
        return;
      }

      // Step 3: Fetch the user's onboarding status.
      let onboardingStatus: string;
      try {
        const { onboarding_status } = await OnboardingAPI.getStatus();
        onboardingStatus = onboarding_status;
      } catch (err) {
        if (cancelled) {
          checkingRef.current = false;
          return;
        }
        const status = err instanceof OnboardingApiError ? err.statusCode : 0;
        if (status === 404) {
          // User not yet in DB — start from the first onboarding step.
          onboardingStatus = "clinic_details_pending";
        } else {
          // Network failure or 5xx — do not silently fall back to
          // clinic_details_pending, as that would reset onboarding progress in
          // the UI for users who have already completed earlier steps.
          console.error("RequireAuth: getStatus() failed", err);
          checkingRef.current = false;
          setAuthError(
            "Unable to load your session. Please try again or log out and back in."
          );
          return;
        }
      }

      if (cancelled) {
        checkingRef.current = false;
        return;
      }

      const isOnboardingRoute = location.pathname.startsWith("/onboarding");

      // Step 4: Onboarding complete — only allow dashboard.
      if (onboardingStatus === "completed") {
        if (isOnboardingRoute) {
          navigate("/dashboard", { replace: true });
          checkingRef.current = false;
          return;
        }
        setAuthorized(true);
        checkingRef.current = false;
        return;
      }

      // Step 5: Onboarding not complete — block dashboard access.
      if (!isOnboardingRoute) {
        const pendingRoute =
          STATUS_TO_ROUTE[onboardingStatus] ?? "/onboarding/clinic-details";
        navigate(pendingRoute, { replace: true });
        checkingRef.current = false;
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
          checkingRef.current = false;
          return;
        }
      }

      // Authenticated, onboarding in progress, on a valid step — allow.
      setAuthorized(true);
      checkingRef.current = false;
    };

    check();

    return () => {
      cancelled = true;
      checkingRef.current = false;
    };
  }, [location.pathname, navigate, retryCount]);

  if (authError) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F5F5F7]">
        <div className="max-w-sm w-full mx-4 rounded-2xl bg-white shadow-sm border border-slate-200 p-8 text-center space-y-4">
          <p className="text-sm text-slate-600">{authError}</p>
          <div className="flex gap-3 justify-center">
            <button
              onClick={() => {
                checkingRef.current = false;
                setAuthError(null);
                setRetryCount(c => c + 1);
              }}
              className="rounded-full bg-[#0066ff] px-5 py-2 text-sm font-medium text-white hover:bg-[#0051cc]"
            >
              Retry
            </button>
            <button
              onClick={async () => {
                try {
                  await signOut();
                } catch {
                  // best-effort; still redirect even if signOut fails
                }
                navigate("/login", { replace: true });
              }}
              className="rounded-full border border-slate-200 px-5 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
            >
              Log out
            </button>
          </div>
        </div>
      </div>
    );
  }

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
