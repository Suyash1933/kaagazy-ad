import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { resetPassword, confirmResetPassword } from "aws-amplify/auth";
import AuthLayout from "../../layouts/AuthLayout";

type Step = "request" | "confirm";

const ForgotPasswordPage: React.FC = () => {
  const navigate = useNavigate();

  const [step, setStep] = useState<Step>("request");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const handleRequestCode = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);


    const username = email.trim().toLowerCase();
    if (!username) {
      setError("Please enter your email.");
      return;
    }

    setIsSubmitting(true);
    try {
      await resetPassword({ username: email.trim() });
      setStep("confirm");
      setInfo("We have sent a reset code to your email.");
    } catch (err: any) {
      console.error("Reset password error", err);
      const message =
        err?.message ||
        "We could not start the reset process. Please try again.";
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleConfirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    const username = email.trim().toLowerCase();

    setIsSubmitting(true);
    try {
      await confirmResetPassword({username,
        confirmationCode: code.trim(),
        newPassword,
      });

      setInfo("Password updated. Redirecting to login.");
      setTimeout(
        () =>
          navigate("/login", {
            state: { passwordResetSuccess: true, email: email.trim().toLowerCase() },
          }),
        800
      );
    } catch (err: any) {
      console.error("Confirm reset error", err);
      const message =
        err?.message || "We could not reset your password. Please try again.";
      setError(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const goToLogin = () => navigate("/login");

  const subtitle =
    step === "request"
      ? "Enter your email and we will send you a password reset code."
      : "Enter the code from your email and choose a new password.";

  return (
    <AuthLayout
      title="Forgot password"
      subtitle={subtitle}
      heroTitleLine1="Reset password"
      heroTitleLine2="Recover access to your EMR"
    >
      {step === "request" ? (
        <form onSubmit={handleRequestCode} className="space-y-4">
          <div>
            <label className="block text-[11px] font-medium text-slate-600">
              Email
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <input
                type="email"
                required
                value={email}
                onChange={e => setEmail(e.target.value)}
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
                placeholder="Enter your email"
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
            className="mt-1 w-40 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isSubmitting ? "Sending..." : "Send reset code"}
          </button>

          <div className="pt-4 text-[11px] text-slate-500">
            Remember your password?
            <button
              type="button"
              onClick={goToLogin}
              className="ml-1 font-medium text-[#0066cc] hover:underline"
            >
              Back to login
            </button>
          </div>
        </form>
      ) : (
        <form onSubmit={handleConfirmReset} className="space-y-4">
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
              Reset code
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <input
                type="text"
                required
                value={code}
                onChange={e => setCode(e.target.value)}
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
                placeholder="Enter the code"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-600">
              New password
            </label>
            <div className="mt-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <input
                type="password"
                required
                value={newPassword}
                onChange={e => setNewPassword(e.target.value)}
                className="w-full border-none bg-transparent text-xs text-slate-900 outline-none placeholder-slate-400"
                placeholder="Enter new password"
              />
            </div>
          </div>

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
                placeholder="Re enter new password"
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
            className="mt-1 w-40 rounded-full bg-[#0066ff] px-4 py-2 text-[11px] font-medium text-white shadow-sm hover:bg-[#0051cc] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isSubmitting ? "Updating..." : "Update password"}
          </button>
        </form>
      )}
    </AuthLayout>
  );
};

export default ForgotPasswordPage;
