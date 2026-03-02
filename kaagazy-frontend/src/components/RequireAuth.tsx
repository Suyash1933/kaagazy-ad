// src/components/RequireAuth.tsx
import React, { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser, signOut } from "aws-amplify/auth";
import { OnboardingAPI, OnboardingApiError } from "../services/onboarding.service";
import { logger } from "../utils/logger";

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

  useEffect(() => {
    /**
     * Stale-closure guard. All branches inside check() test this flag before
     * calling navigate() or setting state. This is the sole concurrency
     * mechanism — no checkingRef gate is needed because concurrent async
     * check() calls that fire from the same effect invocation cannot happen
     * (check() is called once per effect run), and the cancelled flag already
     * prevents stale state updates when a newer effect supersedes an older one.
     */
    let cancelled = false;
    setAuthorized(false);
    setAuthError(null);

    const check = async () => {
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
          // 404: user record not in DB — could be a new user or a data
          // integrity issue. Log a distinct warning so production 404s
          // (which should be rare for existing users) are visible in logs.
          logger.warn(
            "RequireAuth: getMe() returned 404 — user record missing from DB, redirecting to role selection"
          );
          navigate("/auth/role", { replace: true });
        } else if (status === 401 || status === 403) {
          // Token invalid or revoked — send to /login to re-authenticate.
          // Redirecting to /auth/role would be wrong: with an invalid token,
          // the setRole call there would also fail, leaving the user in a
          // broken loop with no way to re-authenticate.
          navigate("/login", { replace: true });
        } else {
          // Network failure or 5xx — surface the error rather than silently
          // redirecting, to prevent a transient server error from resetting
          // the user's role or onboarding progress.
          logger.error("RequireAuth: getMe() failed", status);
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
          // User record not yet in DB — start from the first onboarding step.
          onboardingStatus = "clinic_details_pending";
        } else {
          // Network failure or 5xx — do not silently fall back to
          // clinic_details_pending, as that would reset onboarding progress in
          // the UI for users who have already completed earlier steps.
          logger.error("RequireAuth: getStatus() failed", status);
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
    };

    check();

    return () => {
      cancelled = true;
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
