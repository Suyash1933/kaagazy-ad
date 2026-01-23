import React from "react";
import KaagazyLogo from "../assets/kaagazy-full.png"; // large wordmark
import SwasthiqSub from "../assets/swasthiq-sub.png"; // small "By swasthiQ" text

type AuthLayoutProps = {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  heroTitleLine1?: string;
  heroTitleLine2?: string;
};

const AuthLayout: React.FC<AuthLayoutProps> = ({
  title,
  subtitle,
  children,
  heroTitleLine1,
  heroTitleLine2,
}) => {
  const line1 = heroTitleLine1 ?? "Welcome back";
  const line2 = heroTitleLine2 ?? "Login to continue";

  return (
    <div className="min-h-screen flex bg-[#f5f5f7]">
      {/* Left gradient panel */}
      <div className="hidden md:flex w-[40%] items-center justify-center bg-[#f5f5f7]">
        <div className="relative h-[620px] w-[460px] rounded-[32px] shadow-[0_32px_80px_rgba(15,23,42,0.35)] overflow-hidden">

          {/* Gradient background */}
          <div
            className="absolute inset-0"
            style={{
              background:
                "linear-gradient(135deg, #007cf0 0%, #00dfd8 50%, #00b3ff 100%)",
            }}
          />

          {/* Glass overlay */}
          <div className="absolute inset-0 rounded-[32px] bg-white/8 border border-white/40 backdrop-blur-sm" />

          {/* Branding (Kaagazy full logo + By SwasthiQ) */}
          <div className="absolute top-8 left-8 flex flex-col gap-1">
            <img
              src={KaagazyLogo}
              alt="Kaagazy"
              className="h-10 object-contain drop-shadow-md"
            />
            <img
              src={SwasthiqSub}
              alt="By SwasthiQ"
              className="h-3 object-contain opacity-90"
            />
          </div>

          {/* Hero text block */}
          <div className="relative h-full flex flex-col justify-center px-10 text-white">
            <h1 className="text-3xl font-semibold leading-snug mt-20">
              {line1}
              <br />
              {line2}
            </h1>
          </div>
        </div>
      </div>

      {/* Right panel */}
      <div className="flex w-full md:w-[60%] items-center justify-center bg-white">
        <div className="w-full max-w-md px-8 py-10 md:px-12 md:py-12">
          <h2 className="text-xl font-semibold text-slate-900 mb-1">
            {title}
          </h2>
          {subtitle && (
            <p className="text-xs text-slate-500 mb-6">{subtitle}</p>
          )}
          {children}
        </div>
      </div>
    </div>
  );
};

export default AuthLayout;
