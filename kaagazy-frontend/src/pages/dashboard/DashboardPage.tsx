import React from "react";
import { useNavigate } from "react-router-dom";
import { signOut } from "aws-amplify/auth";

const DashboardPage: React.FC = () => {
  const navigate = useNavigate();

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
      <div className="flex-1 flex flex-col">
        <header className="h-14 border-b border-slate-200 bg-white flex items-center justify-between px-6">
          <span className="text-sm font-medium text-slate-800">
            Kaagazy EMR – Dashboard (placeholder for Sprint 2)
          </span>
          <button
            onClick={handleSignOut}
            className="text-xs rounded-full border border-slate-300 px-3 py-1 hover:bg-slate-50"
          >
            Sign out
          </button>
        </header>

        <main className="flex-1 p-8">
          <div className="text-slate-600 text-sm">
            You are signed in. Sprint 2 will replace this screen with Patient
            Master and Records.
          </div>
        </main>
      </div>
    </div>
  );
};

export default DashboardPage;
