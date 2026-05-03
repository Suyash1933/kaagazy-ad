import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { signOut, getCurrentUser } from "aws-amplify/auth";
import Sidebar from "../../components/Sidebar";
import PageContainer from "../../components/PageContainer";

const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [userEmail, setUserEmail] = useState("");

  useEffect(() => {
    getCurrentUser()
      .then((u) => setUserEmail(u.signInDetails?.loginId || u.username || ""))
      .catch(() => {});
  }, []);

  const handleSignOut = async () => {
    try {
      await signOut();
    } catch (err) {
      console.error("Sign out error", err);
    } finally {
      navigate("/login", { replace: true });
    }
  };

  return (
    <div className="min-h-screen bg-[#f5f5f7] flex">
      <Sidebar />

      {/* Main area — offset for sidebar */}
      <div className="flex-1 flex flex-col pl-0 lg:pl-[72px]">
        {/* Top header */}
        <header className="h-14 border-b border-slate-200 bg-white flex items-center justify-between px-6 sticky top-0 z-20">
          <span className="text-sm font-semibold text-slate-800">
            Dashboard
          </span>
          <div className="flex items-center gap-4">
            {userEmail && (
              <span className="text-xs text-slate-500 hidden sm:inline">
                {userEmail}
              </span>
            )}
            <button
              onClick={handleSignOut}
              className="text-xs rounded-full border border-slate-300 px-4 py-1.5 font-medium text-slate-600 hover:bg-slate-50 hover:border-slate-400 transition-colors"
            >
              Sign out
            </button>
          </div>
        </header>

        {/* Content */}
        <div className="flex-1 p-4 sm:p-6 lg:p-8">
          <PageContainer className="p-6 sm:p-8">
            {/* Welcome */}
            <h1 className="text-xl font-bold text-slate-900">
              Welcome to Kaagazy EMR
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Quick actions to get started
            </p>

            {/* Quick action cards */}
            <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <QuickAction
                title="Patients"
                description="View and manage patient records"
                icon={<UsersIcon />}
                onClick={() => navigate("/patients")}
              />
              <QuickAction
                title="Start Visit"
                description="Begin a new consultation"
                icon={<StethoscopeIcon />}
                onClick={() => navigate("/start-visit")}
              />
              <QuickAction
                title="Vitals Trend"
                description="Track patient vitals over time"
                icon={<ChartIcon />}
                onClick={() => navigate("/vitals/trend")}
              />
            </div>
          </PageContainer>
        </div>
      </div>
    </div>
  );
};

/* ── Quick action card ──────────────────────────────────────────────────── */

interface QuickActionProps {
  title: string;
  description: string;
  icon: React.ReactNode;
  onClick: () => void;
}

const QuickAction: React.FC<QuickActionProps> = ({ title, description, icon, onClick }) => (
  <button
    onClick={onClick}
    className="flex items-start gap-4 rounded-xl border border-slate-200 bg-white p-5 text-left hover:border-indigo-300 hover:shadow-md transition-all group"
  >
    <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 group-hover:bg-indigo-100 transition-colors">
      {icon}
    </div>
    <div>
      <p className="text-sm font-semibold text-slate-900">{title}</p>
      <p className="mt-0.5 text-xs text-slate-500">{description}</p>
    </div>
  </button>
);

/* ── Icons ──────────────────────────────────────────────────────────────── */

const UsersIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
    <path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
  </svg>
);

const StethoscopeIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3" />
    <path d="M8 15v1a6 6 0 0 0 6 6 6 6 0 0 0 6-6v-4" /><circle cx="20" cy="10" r="2" />
  </svg>
);

const ChartIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M3 3v18h18" /><path d="m19 9-5 5-4-4-3 3" />
  </svg>
);

export default DashboardPage;
