import React from "react";
import type { DoctorStats } from "../../schemas/doctor.schema";

export type StatFilterKey = "total" | "active" | "departments" | null;

interface DoctorStatsBarProps {
  stats: DoctorStats | null;
  loading?: boolean;
  activeFilter?: StatFilterKey;
  onTotalDoctorsClick?: () => void;
  onActiveTodayClick?: () => void;
  onDepartmentsClick?: () => void;
  onPatientsTodayClick?: () => void;
}

const StatCard: React.FC<{
  icon: React.ReactNode;
  iconBg: string;
  value: number | string;
  label: string;
  badge: string;
  badgeColor: string;
  loading?: boolean;
  isActive?: boolean;
  isClickable?: boolean;
  onClick?: () => void;
}> = ({ icon, iconBg, value, label, badge, badgeColor, loading, isActive, isClickable, onClick }) => (
  <div
    onClick={onClick}
    className={`flex-1 min-w-0 bg-white rounded-2xl border px-5 py-4 flex items-center gap-4 shadow-sm transition-all
      ${isClickable ? "cursor-pointer hover:shadow-md hover:-translate-y-0.5" : ""}
      ${isActive ? "border-indigo-300 ring-2 ring-indigo-100 shadow-md" : "border-slate-100"}
    `}
  >
    <div className={`flex-shrink-0 w-12 h-12 rounded-xl flex items-center justify-center ${iconBg} ${isActive ? "scale-105" : ""} transition-transform`}>
      {icon}
    </div>
    <div className="flex-1 min-w-0">
      {loading ? (
        <div className="space-y-2">
          <div className="h-6 w-10 bg-slate-100 rounded animate-pulse" />
          <div className="h-3.5 w-24 bg-slate-100 rounded animate-pulse" />
        </div>
      ) : (
        <>
          <div className="flex items-center gap-2">
            <span className="text-2xl font-bold text-slate-900">{value}</span>
            <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${isActive ? "bg-indigo-100 text-indigo-600" : badgeColor}`}>
              {isActive ? "Active Filter" : badge}
            </span>
          </div>
          <p className="text-sm text-slate-500 mt-0.5">{label}</p>
        </>
      )}
    </div>
    {isClickable && !loading && (
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke={isActive ? "#6366f1" : "#94a3b8"} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="flex-shrink-0">
        <polyline points="9 18 15 12 9 6" />
      </svg>
    )}
  </div>
);

const DoctorStatsBar: React.FC<DoctorStatsBarProps> = ({
  stats,
  loading,
  activeFilter,
  onTotalDoctorsClick,
  onActiveTodayClick,
  onDepartmentsClick,
  onPatientsTodayClick,
}) => {
  return (
    <div className="flex gap-4 flex-wrap">
      {/* Total Doctors */}
      <StatCard
        loading={loading}
        iconBg="bg-blue-50"
        isClickable
        isActive={activeFilter === "total"}
        onClick={onTotalDoctorsClick}
        icon={
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#3B82F6" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
            <circle cx="9" cy="7" r="4"/>
            <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
            <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
          </svg>
        }
        value={stats?.totalDoctors ?? 0}
        label="Total Doctors"
        badge="Total"
        badgeColor="bg-slate-100 text-slate-500"
      />

      {/* Active Today */}
      <StatCard
        loading={loading}
        iconBg="bg-emerald-50"
        isClickable
        isActive={activeFilter === "active"}
        onClick={onActiveTodayClick}
        icon={
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#10B981" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="10"/>
            <polyline points="12 6 12 12 16 14"/>
          </svg>
        }
        value={stats?.presentToday ?? 0}
        label="Active Today"
        badge="Active"
        badgeColor="bg-emerald-50 text-emerald-600"
      />

      {/* Departments */}
      <StatCard
        loading={loading}
        iconBg="bg-purple-50"
        isClickable
        isActive={activeFilter === "departments"}
        onClick={onDepartmentsClick}
        icon={
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#8B5CF6" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
            <polyline points="9 22 9 12 15 12 15 22"/>
          </svg>
        }
        value={stats?.departments ?? 0}
        label="Departments"
        badge="Active"
        badgeColor="bg-purple-50 text-purple-600"
      />

      {/* Patients Today — navigates to Roaster */}
      <StatCard
        loading={loading}
        iconBg="bg-orange-50"
        isClickable
        isActive={false}
        onClick={onPatientsTodayClick}
        icon={
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#F97316" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
            <circle cx="9" cy="7" r="4"/>
            <path d="M22 11v6"/>
            <path d="M19 14h6"/>
          </svg>
        }
        value={stats?.patientsToday ?? 0}
        label="Patients Scheduled Today"
        badge="Today"
        badgeColor="bg-orange-50 text-orange-600"
      />
    </div>
  );
};

export default DoctorStatsBar;
