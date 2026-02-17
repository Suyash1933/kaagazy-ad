import React, { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { getCurrentUser } from "aws-amplify/auth";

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
        const user = await getCurrentUser();
        const userId = user.userId;

        const onboardingDone =
          localStorage.getItem(`kaagazy_onboarding_complete_${userId}`) === "true";

        if (cancelled) return;

        if (!onboardingDone && location.pathname !== "/onboarding") {
          navigate("/onboarding", { replace: true });
          return;
        }

        if (onboardingDone && location.pathname === "/onboarding") {
          navigate("/dashboard", { replace: true });
          return;
        }

        setAllowed(true);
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
