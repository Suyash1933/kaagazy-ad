import React, { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser, fetchUserAttributes } from "aws-amplify/auth";

type RequireAuthProps = {
  children: React.ReactNode;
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
        // First: ensure user is logged in
        await getCurrentUser();

        // Next: fetch attributes to see onboarding status
        const attrs = await fetchUserAttributes();
        const onboardingDone = attrs["custom:onboarding_complete"] === "true";

        if (cancelled) return;

        // If onboarding is NOT done and we are not already on onboarding page → redirect
        if (!onboardingDone && location.pathname !== "/onboarding") {
          navigate("/onboarding", { replace: true });
          return;
        }

        // If onboarding IS done and user tries to go back to onboarding → redirect to dashboard
        if (onboardingDone && location.pathname === "/onboarding") {
          navigate("/dashboard", { replace: true });
          return;
        }

        setAllowed(true);
      } catch (err) {
        console.warn("User not authenticated", err);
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
      <div className="min-h-screen flex items-center justify-center bg-[#f5f5f7]">
        <div className="text-sm text-slate-500">Checking session...</div>
      </div>
    );
  }

  if (!allowed) return null;

  return <>{children}</>;
};

export default RequireAuth;
 