import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { signUp, confirmSignUp, signInWithRedirect } from "aws-amplify/auth";
import AuthLayout from "../../layouts/AuthLayout";

type Step = "form" | "verify";

const SignUpPage: React.FC = () => {
  const navigate = useNavigate();

  const [step, setStep] = useState<Step>("form");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"Doctor" | "Receptionist" | "Admin">(
    "Doctor"
  );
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
      await signInWithRedirect({ provider: "Google" });
      // Redirect is handled by Cognito + Amplify
    } catch (err: any) {
      console.error("Google sign in error:", err);
      setError("Could not start Google sign in. Please try again.");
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
            name: fullName.trim(),
            "custom:role": role,
          },
        },
      });

      setCognitoUsername(result.userId ?? trimmedEmail);
      setStep("verify");
      setInfo("We have sent a verification code to your email.");
    } catch (err: any) {
      console.error("Sign up error", err);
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
      console.error("Confirm sign up error", err);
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
            <label className="block text-[11px] font-medium text-slate-600">
              Email
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <input
                type="email"
                value={email}
                disabled
                className="w-full border-none bg-transparent text-xs text-slate-500 outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-600">
              Verification code
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <input
                type="text"
                required
                value={verificationCode}
                onChange={e => setVerificationCode(e.target.value)}
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
                placeholder="Enter the 6 digit code"
              />
            </div>
          </div>

          {error && (
            <p className="text-[11px] text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
              {error}
            </p>
          )}
          {info && (
            <p className="text-[11px] text-emerald-700 bg-emerald-50 border border-emerald-100 rounded-lg px-3 py-2">
              {info}
            </p>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-1 w-32 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isSubmitting ? "Verifying..." : "Confirm"}
          </button>

          <div className="pt-4 text-[11px] text-slate-500">
            Already verified?
            <button
              type="button"
              onClick={goToLogin}
              className="ml-1 font-medium text-[#0066cc] hover:underline"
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
        {/* Full name */}
        <div>
          <label className="block text-[11px] font-medium text-slate-600">
            Full name
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <input
              type="text"
              required
              value={fullName}
              onChange={e => setFullName(e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="Enter your full name"
            />
          </div>
        </div>

        {/* Email + role row */}
        <div className="flex gap-3">
          <div className="flex-1">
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

          <div className="w-32">
            <label className="block text-[11px] font-medium text-slate-600">
              Role
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <select
                value={role}
                onChange={e =>
                  setRole(e.target.value as "Doctor" | "Receptionist" | "Admin")
                }
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none"
              >
                <option value="Doctor">Doctor</option>
                <option value="Receptionist">Receptionist</option>
                <option value="Admin">Admin</option>
              </select>
            </div>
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
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="Create a password"
            />
          </div>
        </div>

        {/* Confirm password */}
        <div>
          <label className="block text-[11px] font-medium text-slate-600">
            Confirm password
          </label>
          <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={e => setConfirmPassword(e.target.value)}
              className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
              placeholder="Re enter your password"
            />
          </div>
        </div>

        {error && (
          <p className="text-[11px] text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-1 w-32 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {isSubmitting ? "Creating..." : "Create account"}
        </button>

        {/* Social – UI only */}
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

        <div className="pt-4 text-[11px] text-slate-500">
          You have an account?
          <button
            type="button"
            onClick={goToLogin}
            className="ml-1 font-medium text-[#0066cc] hover:underline"
          >
            Sign in
          </button>
        </div>
      </form>
    </AuthLayout>
  );
};

export default SignUpPage;
