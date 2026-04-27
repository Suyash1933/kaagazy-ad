import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { OnboardingAPI } from "../../services/onboarding.service";
import KaagazyLogo from "../../assets/kaagazy-full.png";
import SwasthiqSub from "../../assets/swasthiq-sub.png";

/* ------------------------------------------------------------------ */
/*  Icons                                                              */
/* ------------------------------------------------------------------ */

const CheckCircleFilledIcon: React.FC<{ className?: string }> = ({
  className,
}) => (
  <svg className={className} viewBox="0 0 24 24" fill="none">
    <circle cx="12" cy="12" r="12" fill="#4ADE80" />
    <path
      d="M7.5 12.5L10.5 15.5L16.5 9.5"
      stroke="white"
      strokeWidth={2.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

/* ------------------------------------------------------------------ */
/*  Page component                                                     */
/* ------------------------------------------------------------------ */

const EmailVerificationPage: React.FC = () => {
  const navigate = useNavigate();
  const [isVerifying, setIsVerifying] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCheckMailbox = () => {
    window.open("https://mail.google.com", "_blank");
  };

  const handleVerifyAndContinue = async () => {
    setError(null);
    setIsVerifying(true);
    try {
      await OnboardingAPI.verifyEmail();
      navigate("/dashboard", { replace: true });
    } catch (err: any) {
      setError(err?.message || "Verification failed. Please try again.");
    } finally {
      setIsVerifying(false);
    }
  };

  return (
    <div
      className="min-h-screen w-full flex flex-col relative"
      style={{
        background:
          "linear-gradient(135deg, #6366f1 0%, #007cf0 25%, #00b3ff 50%, #00dfd8 100%)",
      }}
    >
      {/* Back button — top left, below branding */}
      <button
        type="button"
        onClick={() => navigate("/onboarding/documents")}
        className="absolute top-6 right-6 sm:top-8 sm:right-8 inline-flex items-center gap-1.5 rounded-full bg-white/15 backdrop-blur-sm border border-white/25 px-4 py-2 text-sm font-medium text-white hover:bg-white/25 transition-colors"
      >
        <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
          <path d="M19 12H5M12 5l-7 7 7 7" />
        </svg>
        Back
      </button>

      {/* Branding — top left */}
      <div className="absolute top-6 left-6 sm:top-8 sm:left-8 flex flex-col gap-1">
        <img
          src={KaagazyLogo}
          alt="Kaagazy"
          className="h-8 sm:h-12 object-contain drop-shadow-md"
        />
        <img
          src={SwasthiqSub}
          alt="By SwasthiQ"
          className="h-2.5 sm:h-3.5 object-contain opacity-90"
        />
      </div>

      {/* Centred content */}
      <div className="flex-1 flex flex-col items-center justify-center px-6 text-center">
        <h1 className="text-3xl sm:text-4xl md:text-5xl lg:text-[56px] font-bold text-white leading-tight tracking-tight">
          We have sent you an E Mail!
        </h1>

        <div className="mt-8 sm:mt-10">
          <CheckCircleFilledIcon className="w-12 h-12 sm:w-14 sm:h-14 mx-auto" />
        </div>

        <p className="mt-6 sm:mt-8 text-xl sm:text-2xl md:text-3xl font-semibold text-white">
          Verify your Email
        </p>

        {error && (
          <p className="mt-4 text-sm text-red-200 bg-red-500/20 border border-red-300/30 rounded-lg px-4 py-2">
            {error}
          </p>
        )}

        <div className="mt-6 sm:mt-8 flex flex-col sm:flex-row items-center gap-4">
          <button
            type="button"
            onClick={handleVerifyAndContinue}
            disabled={isVerifying}
            className="rounded-full bg-white px-8 sm:px-10 py-3 sm:py-3.5 text-sm sm:text-base font-medium text-slate-700 shadow-lg hover:bg-slate-50 transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isVerifying ? "Verifying..." : "Verify & Continue"}
          </button>
          <button
            type="button"
            onClick={handleCheckMailbox}
            className="rounded-full bg-white/15 backdrop-blur-sm border border-white/25 px-8 sm:px-10 py-3 sm:py-3.5 text-sm sm:text-base font-medium text-white hover:bg-white/25 transition-colors"
          >
            Check Mailbox
          </button>
        </div>
      </div>
    </div>
  );
};

export default EmailVerificationPage;
