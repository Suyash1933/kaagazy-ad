// src/pages/auth/LoginPage.tsx
import React, { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { signIn, getCurrentUser, signInWithRedirect, fetchAuthSession } from "aws-amplify/auth";
import { Hub } from "aws-amplify/utils";
import AuthLayout from "../../layouts/AuthLayout";
import { OnboardingAPI } from "../../services/onboarding.service";

const ONBOARDING_STEP_ROUTES: Record<string, string> = {
  clinic_details_pending: "/onboarding/clinic-details",
  documents_pending: "/onboarding/documents",
  email_verification_pending: "/onboarding/email-verification",
};

const LoginPage: React.FC = () => {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * Persist the Cognito ID token in a cookie so the backend can read the
   * user's real email, name, and role when creating the user record.
   */
  const saveIdTokenCookie = async () => {
    try {
      const session = await fetchAuthSession();
      const idToken = session.tokens?.idToken?.toString();
      if (idToken) {
        // 1-hour expiry matches the default Cognito ID token lifetime.
        document.cookie = `kaagazy_id_token=${idToken}; path=/; max-age=3600; samesite=strict`;
      }
    } catch {
      // Non-critical — proceed without saving.
    }
  };

  /**
   * After a successful sign-in (email/password or Google OAuth), check the
   * user's onboarding status and redirect to the appropriate route.
   */
  const redirectAfterLogin = useCallback(async () => {
    await saveIdTokenCookie();

    // Check if the user has selected a role yet. If not, send them to the
    // role selection page before proceeding to onboarding.
    try {
      const { role } = await OnboardingAPI.getMe();
      if (!role) {
        navigate("/auth/role", { replace: true });
        return;
      }
    } catch {
      navigate("/auth/role", { replace: true });
      return;
    }

    try {
      const { onboarding_status } = await OnboardingAPI.getStatus();
      if (onboarding_status === "completed") {
        navigate("/dashboard", { replace: true });
      } else {
        const route =
          ONBOARDING_STEP_ROUTES[onboarding_status] ??
          "/onboarding/clinic-details";
        navigate(route, { replace: true });
      }
    } catch {
      // User not yet in DB — start onboarding from the first step.
      navigate("/onboarding/clinic-details", { replace: true });
    }
  }, [navigate]);

  useEffect(() => {
    let cancelled = false;

    // Check if the user is already signed in (e.g. returning to the login page
    // mid-session or after a page refresh).
    const checkAlreadySignedIn = async () => {
      try {
        await getCurrentUser();
        if (!cancelled) {
          await redirectAfterLogin();
        }
      } catch {
        // Not signed in — stay on the login page.
      }
    };

    checkAlreadySignedIn();

    // Listen for Amplify's signedIn event so we can redirect correctly after
    // the Google OAuth redirect completes (tokens may not be available yet
    // when checkAlreadySignedIn runs at page load).
    const unsubscribe = Hub.listen("auth", ({ payload }) => {
      if (payload.event === "signedIn" && !cancelled) {
        redirectAfterLogin();
      }
    });

    return () => {
      cancelled = true;
      unsubscribe();
    };
  }, [redirectAfterLogin]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const { isSignedIn, nextStep } = await signIn({
        username: email.trim(),
        password,
      });

      if (!isSignedIn) {
        console.warn("Sign in requires additional step:", nextStep);
        setError("Additional verification is required for this account.");
        setIsSubmitting(false);
        return;
      }

      await redirectAfterLogin();
    } catch (err: any) {
      const message =
        err?.name === "NotAuthorizedException"
          ? "Incorrect email or password."
          : err?.message || "Unable to sign in. Please try again.";
      setError(message);
      setIsSubmitting(false);
    }
  };

  const handleGoogleSignIn = async () => {
    try {
      setError(null);
      await signInWithRedirect({ provider: "Google" });
      // Amplify handles the redirect; the Hub listener above will fire
      // signedIn when the user returns and tokens are processed.
    } catch (err: any) {
      console.error("Google sign in error:", err);
      setError("Could not start Google sign in. Please try again.");
    }
  };

  const goToForgotPassword = () => navigate("/forgot-password");
  const goToSignUp = () => navigate("/signup");

  return (
    <AuthLayout
      title="Login"
      subtitle="Use your clinic email and password to continue."
      heroTitleLine1="Welcome back"
      heroTitleLine2="Login to continue"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Email */}
        <div>
          <label htmlFor="email" className="block text-sm font-medium text-slate-600">
            Email
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
            <input
              id="email"
              type="email"
              required
              name="email"
              autoComplete="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your email"
            />
          </div>
        </div>

        {/* Password */}
        <div>
          <label htmlFor="password" className="block text-sm font-medium text-slate-600">
            Password
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
            <input
              id="password"
              type="password"
              required
              name="password"
              autoComplete="current-password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your password"
            />
          </div>
        </div>

        {/* Error */}
        {error && (
          <p className="text-sm text-red-600 bg-red-50 border border-red-100 rounded-lg px-4 py-3">
            {error}
          </p>
        )}

        {/* Forgot password */}
        <div className="flex justify-end">
          <button
            type="button"
            onClick={goToForgotPassword}
            className="text-sm text-[#0066cc] hover:underline"
          >
            Forgot Password?
          </button>
        </div>

        {/* Login button */}
        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-1 w-32 rounded-full bg-[#0066ff] px-6 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {isSubmitting ? "Logging in..." : "Login"}
        </button>

        {/* Social login */}
        <div className="pt-4 space-y-2">
          <p className="text-sm text-slate-500">Or login with</p>
          <div className="flex items-center gap-3">
            {/* Apple */}
            <button
              type="button"
              className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-200 bg-white shadow-sm hover:bg-slate-50 transition-colors"
              aria-label="Sign in with Apple"
            >
              <svg viewBox="0 0 24 24" className="w-6 h-6 fill-slate-900">
                <path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.8-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z" />
              </svg>
            </button>
            {/* Google */}
            <button
              type="button"
              onClick={handleGoogleSignIn}
              className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-200 bg-white shadow-sm hover:bg-slate-50 transition-colors"
              aria-label="Sign in with Google"
            >
              <svg viewBox="0 0 24 24" className="w-6 h-6">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" />
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
              </svg>
            </button>
          </div>
        </div>

        {/* Sign up link */}
        <div className="pt-4 text-sm text-slate-500">
          Do not have an account?
          <button
            type="button"
            onClick={goToSignUp}
            className="ml-1 font-medium text-[#0066cc] hover:underline text-sm"
          >
            Sign up
          </button>
        </div>
      </form>
    </AuthLayout>
  );
};

export default LoginPage;
