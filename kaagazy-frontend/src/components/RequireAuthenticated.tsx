// src/components/RequireAuthenticated.tsx
import React, { useEffect, useState } from "react";
import { Outlet, useNavigate } from "react-router-dom";
import { getCurrentUser } from "aws-amplify/auth";

/**
 * Lightweight auth wrapper that only verifies a valid Cognito session.
 * No onboarding or role logic — use RequireAuth for fully-protected routes.
 *
 * Used to wrap routes (e.g. /auth/role) that must be authenticated but
 * cannot sit inside RequireAuth, because RequireAuth itself redirects to
 * those routes and nesting them would create an infinite redirect loop.
 *
 * Provides defense-in-depth: even if RoleSelectionPage's internal guard is
 * removed during a refactor, this wrapper still blocks unauthenticated access.
 */
const RequireAuthenticated: React.FC = () => {
  const navigate = useNavigate();
  const [authenticated, setAuthenticated] = useState(false);

  useEffect(() => {
    let cancelled = false;

    getCurrentUser()
      .then(() => {
        if (!cancelled) setAuthenticated(true);
      })
      .catch(() => {
        if (!cancelled) navigate("/login", { replace: true });
      });

    return () => {
      cancelled = true;
    };
  }, [navigate]);

  if (!authenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F5F5F7]">
        <div className="text-sm text-slate-500">Checking session…</div>
      </div>
    );
  }

  return <Outlet />;
};

export default RequireAuthenticated;
