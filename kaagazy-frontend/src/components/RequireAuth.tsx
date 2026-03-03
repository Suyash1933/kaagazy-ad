import React, { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser, signOut } from "aws-amplify/auth";
import { OnboardingAPI, OnboardingApiError } from "../services/onboarding.service";
import { logger } from "../utils/logger";

const STEP_ORDER = [
  "clinic_details_pending",
  "documents_pending",
  "email_verification_pending",
] as const;

const STATUS_TO_ROUTE: Record<string, string> = {
  clinic_details_pending: "/onboarding/clinic-details",
  documents_pending: "/onboarding/documents",
  email_verification_pending: "/onboarding/email-verification",
};

const ROUTE_TO_STATUS: Record<string, string> = {
  "/onboarding/clinic-details": "clinic_details_pending",
  "/onboarding/documents": "documents_pending",
  "/onboarding/email-verification": "email_verification_pending",
};

const CHECK_TIMEOUT_MS = 10_000;

const RequireAuth: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const [authorized, setAuthorized] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);

  useEffect(() => {
    // Stale-closure guard: all state updates and navigation are gated on this flag.
    let cancelled = false;
    setAuthorized(false);
    setAuthError(null);

    const timeoutId = setTimeout(() => {
      if (!cancelled) {
        cancelled = true;
        setAuthError(
          "Session check is taking too long. Please retry or log out."
        );
      }
    }, CHECK_TIMEOUT_MS);

    const check = async () => {
      // Steps 1 + 2 run in parallel: Cognito session check and role lookup
      // are independent, so firing them simultaneously cuts one round-trip.
      const [userResult, meResult] = await Promise.allSettled([
        getCurrentUser(),
        OnboardingAPI.getMe(),
      ]);

      if (userResult.status === "rejected") {
        if (!cancelled) navigate("/login", { replace: true });
        return;
      }

      if (meResult.status === "rejected") {
        if (cancelled) return;
        const err = meResult.reason;
        const status = err instanceof OnboardingApiError ? err.statusCode : 0;
        if (status === 404) {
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
          logger.error("RequireAuth: getMe() failed", status);
          setAuthError(
            "Unable to reach the server. Please check your connection and try again."
          );
        }
        return;
      }

      const { role } = meResult.value;
      if (!role) {
        if (!cancelled) navigate("/auth/role", { replace: true });
        return;
      }

      let onboardingStatus: string;
      try {
        const { onboarding_status } = await OnboardingAPI.getStatus();
        onboardingStatus = onboarding_status;
      } catch (err) {
        if (cancelled) return;
        const status = err instanceof OnboardingApiError ? err.statusCode : 0;
        if (status === 404) {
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

      if (onboardingStatus === "completed") {
        if (isOnboardingRoute) {
          navigate("/dashboard", { replace: true });
          return;
        }
        setAuthorized(true);
        return;
      }

      if (!isOnboardingRoute) {
        const pendingRoute =
          STATUS_TO_ROUTE[onboardingStatus] ?? "/onboarding/clinic-details";
        navigate(pendingRoute, { replace: true });
        return;
      }

      // Enforce the exact current onboarding step — blocks both forward jumps
      // and backward navigation to prevent forms re-submitting saved data.
      const routeStatus = ROUTE_TO_STATUS[location.pathname];
      if (routeStatus) {
        const userStepIndex = STEP_ORDER.indexOf(
          onboardingStatus as (typeof STEP_ORDER)[number]
        );
        const routeStepIndex = STEP_ORDER.indexOf(
          routeStatus as (typeof STEP_ORDER)[number]
        );

        if (routeStepIndex > userStepIndex) {
          const pendingRoute =
            STATUS_TO_ROUTE[onboardingStatus] ?? "/onboarding/clinic-details";
          navigate(pendingRoute, { replace: true });
          return;
        }
      }

      setAuthorized(true);
    };

    check().finally(() => clearTimeout(timeoutId));

    return () => {
      cancelled = true;
      clearTimeout(timeoutId);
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
