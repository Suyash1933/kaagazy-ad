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
   *
   * Reset strategy: the cleanup sets this to false so that the incoming
   * effect can immediately start a new check. The async check() function
   * uses a single try/finally to reset it on completion — there are no
   * scattered resets inside the body, which previously allowed a second
   * invocation to start while the first was still awaiting an API response.
   */
  const checkingRef = useRef(false);

  useEffect(() => {
    if (checkingRef.current) return;

    let cancelled = false;
    checkingRef.current = true;
    setAuthorized(false);
    setAuthError(null);

    const check = async () => {
      // checkingRef.current is reset exactly once, in the finally block below.
      // Do NOT add checkingRef.current = false anywhere else in this function.
      try {
        // Step 1: Verify the user is authenticated.
        try {
          await getCurrentUser();
        } catch {
          if (!cancelled) navigate("/login", { replace: true });
          return;
        }

        // Step 2: Check the user has selected a role (DB is authoritative).
        try {
          const { role } = await OnboardingAPI.getMe();
          if (!role) {
            if (!cancelled) navigate("/auth/role", { replace: true });
            return;
          }
        } catch (err) {
          if (cancelled) return;
          const status = err instanceof OnboardingApiError ? err.statusCode : 0;
          if (status === 404) {
            // 404 means the user record doesn't exist in the DB at all.
            // Log a distinct warning so this can be distinguished from a
            // normal 401/403 auth failure — a 404 in production for a user
            // who has already onboarded may indicate a data integrity issue.
            console.warn(
              "RequireAuth: getMe() returned 404 — user record missing from DB, redirecting to role selection"
            );
            navigate("/auth/role", { replace: true });
          } else if (status === 401 || status === 403) {
            // Token invalid or forbidden — send to role selection.
            navigate("/auth/role", { replace: true });
          } else {
            // Network failure or 5xx — do not silently redirect. Surfacing this
            // prevents a transient server error from resetting the user's role.
            console.error("RequireAuth: getMe() failed", status);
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
          if (cancelled) return;
          const status = err instanceof OnboardingApiError ? err.statusCode : 0;
          if (status === 404) {
            // User not yet in DB — start from the first onboarding step.
            onboardingStatus = "clinic_details_pending";
          } else {
            // Network failure or 5xx — do not silently fall back to
            // clinic_details_pending, as that would reset onboarding progress in
            // the UI for users who have already completed earlier steps.
            console.error("RequireAuth: getStatus() failed", status);
            setAuthError(
              "Unable to load your session. Please try again or log out and back in."
            );
            return;
          }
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

        // Step 6: On an onboarding route — enforce the exact current step.
        // Both forward jumps (skipping steps) and backward navigation
        // (returning to a completed step) are blocked to prevent forms from
        // re-submitting and overwriting already-saved data.
        const routeStatus = ROUTE_TO_STATUS[location.pathname];
        if (routeStatus) {
          const userStepIndex = STEP_ORDER.indexOf(
            onboardingStatus as (typeof STEP_ORDER)[number]
          );
          const routeStepIndex = STEP_ORDER.indexOf(
            routeStatus as (typeof STEP_ORDER)[number]
          );

          if (routeStepIndex !== userStepIndex) {
            // User is not on their current pending step — redirect to it.
            const pendingRoute =
              STATUS_TO_ROUTE[onboardingStatus] ?? "/onboarding/clinic-details";
            navigate(pendingRoute, { replace: true });
            return;
          }
        }

        // Authenticated, onboarding in progress, on a valid step — allow.
        setAuthorized(true);
      } finally {
        // Single canonical reset point. Keeping this in finally (rather than
        // scattered across early returns) ensures the gate is always released
        // exactly once, even if an unhandled exception is thrown.
        checkingRef.current = false;
      }
    };

    check();

    return () => {
      cancelled = true;
      // Reset the gate so the incoming effect (triggered by the navigation
      // that caused this cleanup) can immediately start a new check.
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
