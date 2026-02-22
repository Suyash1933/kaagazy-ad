import React from "react";
import KaagazyLogo from "../assets/kaagazy-full.png";
import SwasthiqSub from "../assets/swasthiq-sub.png";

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
    <div className="min-h-screen flex">
      {/* ── Left gradient panel — full height, edge-to-edge ── */}
      <div
        className="hidden md:flex w-[40%] min-h-screen flex-col relative"
        style={{
          background:
            "linear-gradient(160deg, #6366f1 0%, #007cf0 35%, #00b3ff 65%, #00dfd8 100%)",
        }}
      >
        {/* Branding */}
        <div className="absolute top-8 left-8 lg:left-10 flex flex-col gap-1">
          <img
            src={KaagazyLogo}
            alt="Kaagazy"
            className="h-10 lg:h-12 object-contain drop-shadow-md"
          />
          <img
            src={SwasthiqSub}
            alt="By SwasthiQ"
            className="h-3 lg:h-3.5 object-contain opacity-90"
          />
        </div>

        {/* Hero text */}
        <div className="flex-1 flex flex-col justify-center px-10 lg:px-14 text-white">
          <h1 className="text-[40px] lg:text-[48px] font-bold leading-[1.1] tracking-tight">
            {line1}
            <br />
            {line2}
          </h1>
        </div>
      </div>

      {/* ── Right panel ── */}
      <div className="flex w-full md:w-[60%] min-h-screen items-center justify-center bg-white">
        <div className="w-full max-w-md px-8 py-10 md:px-12 md:py-12">
          {/* Mobile branding */}
          <div className="md:hidden mb-8 flex flex-col gap-1">
            <img
              src={KaagazyLogo}
              alt="Kaagazy"
              className="h-8 object-contain object-left"
            />
            <img
              src={SwasthiqSub}
              alt="By SwasthiQ"
              className="h-2.5 object-contain object-left opacity-90"
            />
          </div>

          <h2 className="text-2xl font-semibold text-slate-900 mb-1">{title}</h2>
          {subtitle && (
            <p className="text-sm text-slate-500 mb-6">{subtitle}</p>
          )}
          {children}
        </div>
      </div>
    </div>
  );
};

export default AuthLayout;
