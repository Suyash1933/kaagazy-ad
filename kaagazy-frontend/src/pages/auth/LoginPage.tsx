import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { signIn } from "aws-amplify/auth";
import { getCurrentUser, signInWithRedirect } from "aws-amplify/auth";
import AuthLayout from "../../layouts/AuthLayout";

const LoginPage: React.FC = () => {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    const checkAlreadySignedIn = async () => {
      try {
        await getCurrentUser();
        if (!cancelled) {
          // User already signed in, send to dashboard
          navigate("/dashboard", { replace: true });
        }
      } catch {
        // Not signed in, this is fine, stay on login page
      }
    };

    checkAlreadySignedIn();

    return () => {
      cancelled = true;
    };
  }, [navigate]);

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
        console.warn("Sign in requires additional step", nextStep);
        setError("Additional verification is required for this account.");
        setIsSubmitting(false);
        return;
      }

      navigate("/dashboard");
    } catch (err: any) {
      console.error("Sign in error", err);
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
    // Redirect is handled by Cognito + Amplify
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
          <label className="block text-[11px] font-medium text-slate-600">
            Email
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your email"
            />
          </div>
        </div>

        {/* Password */}
        <div>
          <label className="block text-[11px] font-medium text-slate-600">
            Password
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your password"
            />
          </div>
        </div>

        {/* Error */}
        {error && (
          <p className="text-[11px] text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        {/* Forgot password */}
        <div className="flex justify-end">
          <button
            type="button"
            onClick={goToForgotPassword}
            className="text-[11px] text-[#0066cc] hover:underline"
          >
            Forgot Password?
          </button>
        </div>

        {/* Login button */}
        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-1 w-24 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {isSubmitting ? "Logging in..." : "Login"}
        </button>

        {/* Social buttons – UI only for now */}
        <div className="pt-4 space-y-2">
          <p className="text-[11px] text-slate-500">Or login with</p>
          <div className="flex items-center gap-4">
            <button
              type="button"
              className="flex h-8 w-8 items-center justify-center rounded-full border border-slate-200 bg-white text-lg"
            >
              
            </button>
            <button
              type="button"
              onClick={handleGoogleSignIn}
              className="flex h-8 w-8 items-center justify-center rounded-full border border-slate-200 bg-white text-xl"
            >
              G
            </button>
          </div>
        </div>

        {/* Sign up link */}
        <div className="pt-4 text-[11px] text-slate-500">
          Do not have an account?
          <button
            type="button"
            onClick={goToSignUp}
            className="ml-1 font-medium text-[#0066cc] hover:underline"
          >
            Sign up
          </button>
        </div>
      </form>
    </AuthLayout>
  );


};

export default LoginPage;
