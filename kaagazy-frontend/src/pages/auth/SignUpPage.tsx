import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { signUp, confirmSignUp, signOut, signInWithRedirect } from "aws-amplify/auth";
import AuthLayout from "../../layouts/AuthLayout";

type Step = "form" | "verify";

const SignUpPage: React.FC = () => {
  const navigate = useNavigate();

  const [step, setStep] = useState<Step>("form");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [verificationCode, setVerificationCode] = useState("");
  const [cognitoUsername, setCognitoUsername] = useState<string | null>(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const handleGoogleSignIn = async () => {
    try {
      setError(null);
      try { await signOut(); } catch { /* ignore if not signed in */ }
      await signInWithRedirect({ provider: "Google" });
    } catch (err: any) {
      console.error("Google sign-in error:", err);
      setError(err?.message || "Could not start Google sign in. Please try again.");
    }
  };

  const handleSubmitSignUp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    try {
      const trimmedEmail = email.trim();

      const result = await signUp({
        username: trimmedEmail,
        password,
        options: {
          userAttributes: {
            email: trimmedEmail,
            given_name: firstName.trim(),
            family_name: lastName.trim(),
          },
        },
      });

      setCognitoUsername(result.userId ?? trimmedEmail);
      setStep("verify");
      setInfo("We have sent a verification code to your email.");
    } catch (err: any) {
      const message =
        err?.message ||
        "We could not create your account. Please try again.";
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSubmitVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (!cognitoUsername) {
      setError("Missing username. Please start sign up again.");
      return;
    }

    setIsSubmitting(true);
    try {
      await confirmSignUp({
        username: cognitoUsername,
        confirmationCode: verificationCode.trim(),
      });

      setInfo("Your account is verified. Redirecting to login.");
      setTimeout(() => navigate("/login"), 800);
    } catch (err: any) {
      const message =
        err?.message || "We could not verify the code. Please try again.";
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const goToLogin = () => navigate("/login");

  if (step === "verify") {
    return (
      <AuthLayout
        title="Verify your email"
        subtitle="Enter the verification code sent to your email to activate your account."
        heroTitleLine1="Verify email"
        heroTitleLine2="Secure your Kaagazy account"
      >
        <form onSubmit={handleSubmitVerify} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-600">
              Email
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
              <input
                type="email"
                value={email}
                disabled
                className="w-full border-none bg-transparent text-sm text-slate-500 outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600">
              Verification code
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
              <input
                type="text"
                required
                value={verificationCode}
                onChange={e => setVerificationCode(e.target.value)}
                className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
                placeholder="Enter the 6 digit code"
              />
            </div>
          </div>

          {error && (
            <p className="text-sm text-red-600 bg-red-50 border border-red-100 rounded-lg px-4 py-3">
              {error}
            </p>
          )}
          {info && (
            <p className="text-sm text-emerald-700 bg-emerald-50 border border-emerald-100 rounded-lg px-4 py-3">
              {info}
            </p>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-1 w-36 rounded-full bg-[#0066ff] px-6 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isSubmitting ? "Verifying..." : "Confirm"}
          </button>

          <div className="pt-4 text-sm text-slate-500">
            Already verified?
            <button
              type="button"
              onClick={goToLogin}
              className="ml-1 font-medium text-[#0066cc] hover:underline text-sm"
            >
              Go to login
            </button>
          </div>
        </form>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Sign up"
      subtitle="Create your clinic account to get started."
      heroTitleLine1="Join us today"
      heroTitleLine2="Create your account"
    >
      <form onSubmit={handleSubmitSignUp} className="space-y-4">
        <div className="flex gap-3">
          <div className="flex-1">
            <label className="block text-sm font-medium text-slate-600">
              First name
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
              <input
                type="text"
                required
                value={firstName}
                onChange={e => setFirstName(e.target.value)}
                className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
                placeholder="First name"
              />
            </div>
          </div>
          <div className="flex-1">
            <label className="block text-sm font-medium text-slate-600">
              Last name
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
              <input
                type="text"
                required
                value={lastName}
                onChange={e => setLastName(e.target.value)}
                className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
                placeholder="Last name"
              />
            </div>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-600">
            Email
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your email"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-600">
            Password
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
            <input
              id="new-password"
              type="password"
              required
              name="new-password"
              autoComplete="new-password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
              placeholder="Create a password"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-600">
            Confirm password
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
            <input
              id="confirm-password"
              type="password"
              required
              name="confirm-password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={e => setConfirmPassword(e.target.value)}
              className="w-full border-none bg-transparent text-sm text-slate-900 outline-none placeholder-slate-400"
              placeholder="Re enter your password"
            />
          </div>
        </div>

        {error && (
          <p className="text-sm text-red-600 bg-red-50 border border-red-100 rounded-lg px-4 py-3">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-1 rounded-full bg-[#0066ff] px-6 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed whitespace-nowrap"
        >
          {isSubmitting ? "Creating..." : "Create account"}
        </button>

        <div className="pt-4 space-y-2">
          <p className="text-sm text-slate-500">Or login with</p>
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-200 bg-white shadow-sm hover:bg-slate-50 transition-colors"
              aria-label="Sign up with Apple"
            >
              <svg viewBox="0 0 24 24" className="w-6 h-6 fill-slate-900">
                <path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.8-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z" />
              </svg>
            </button>
            <button
              type="button"
              onClick={handleGoogleSignIn}
              className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-200 bg-white shadow-sm hover:bg-slate-50 transition-colors"
              aria-label="Sign up with Google"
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

        <div className="pt-4 text-sm text-slate-500">
          You have an account?
          <button
            type="button"
            onClick={goToLogin}
            className="ml-1 font-medium text-[#0066cc] hover:underline text-sm"
          >
            Sign in
          </button>
        </div>
      </form>
    </AuthLayout>
  );
};

export default SignUpPage;
