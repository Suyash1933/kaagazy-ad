import React, { useState } from "react";
import { NavLink } from "react-router-dom";

// ─── Icons ────────────────────────────────────────────────────────────────────
const IcDashboard = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <line x1="3" y1="6" x2="21" y2="6" /><line x1="3" y1="12" x2="21" y2="12" /><line x1="3" y1="18" x2="21" y2="18" />
  </svg>
);
const IcDiagnosis = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
  </svg>
);
const IcCalendar = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" />
  </svg>
);
const IcPatients = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
    <path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
  </svg>
);
const IcDoctors = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3" />
    <path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4" /><circle cx="20" cy="10" r="2" />
  </svg>
);
const IcPharmacy = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M10.5 20.5L20.5 10.5C20.9683 10.0421 21.3401 9.49606 21.5951 8.89352C21.85 8.29099 21.983 7.64389 21.9863 6.98965C21.9896 6.33541 21.8632 5.687 21.6143 5.08192C21.3655 4.47684 20.9991 3.92709 20.5365 3.46447C20.0739 3.00184 19.5241 2.63552 18.9191 2.38668C18.314 2.13783 17.6656 2.01141 17.0113 2.01471C16.3571 2.01802 15.71 2.15098 15.1075 2.40593C14.5049 2.66087 13.9589 3.03273 13.5 3.5L3.5 13.5C3.03371 13.9579 2.66185 14.5039 2.4069 15.1065C2.15196 15.709 2.01899 16.3561 2.01569 17.0104C2.01238 17.6646 2.13881 18.313 2.38765 18.9181C2.6365 19.5232 3.00282 20.0729 3.46545 20.5355C3.92807 20.9982 4.47782 21.3645 5.0829 21.6133C5.68798 21.8622 6.33638 21.9886 6.99063 21.9853C7.64487 21.982 8.29197 21.849 8.8945 21.5941C9.49703 21.3391 10.0431 20.9673 10.5 20.5Z" />
    <path d="M8.5 8.5L15.5 15.5" />
  </svg>
);
const IcAI = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 0 0-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 0 0 3.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 0 0 3.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 0 0-3.09 3.09z" />
    <path d="M18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 0 0-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 0 0 2.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 0 0 2.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 0 0-2.456 2.456z" />
  </svg>
);
const IcSettings = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <circle cx="12" cy="12" r="3" />
    <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
  </svg>
);
const IcSearch = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0 text-slate-400" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" viewBox="0 0 24 24">
    <circle cx="11" cy="11" r="8" /><path d="m21 21-4.35-4.35" />
  </svg>
);
const IcLayout = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0 text-slate-400" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <rect x="3" y="3" width="18" height="18" rx="2" />
    <path d="M9 3v18" /><path d="M3 9h6" />
  </svg>
);
const IcChevronDown = () => (
  <svg className="w-3.5 h-3.5 flex-shrink-0 text-slate-400" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polyline points="6 9 12 15 18 9" />
  </svg>
);
const IcPlus = () => (
  <svg className="w-[18px] h-[18px] flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" viewBox="0 0 24 24">
    <path d="M12 5v14M5 12h14" />
  </svg>
);
const IcPeople = () => (
  <svg className="w-5 h-5 text-slate-600" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" />
    <path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
  </svg>
);

// ─── Nav config ───────────────────────────────────────────────────────────────
interface NavItem {
  icon: React.ReactNode;
  label: string;
  path: string;
  badge?: string;
  bold?: boolean;
}

const NAV_TOP: NavItem[] = [
  { icon: <IcDashboard />, label: "Dashboard",    path: "/dashboard" },
  { icon: <IcDiagnosis />, label: "Diagnosis",    path: "/diagnosispad1" },
  { icon: <IcCalendar />,  label: "Appointments", path: "/appointments" },
  { icon: <IcPatients />,  label: "Patients",     path: "/patients",  badge: "19", bold: true },
  { icon: <IcDoctors />,   label: "Doctors",      path: "/doctors",   badge: "19", bold: true },
  { icon: <IcPharmacy />,  label: "Pharmacy",     path: "/pharmacy" },
];

// ─── Sidebar ──────────────────────────────────────────────────────────────────
const Sidebar: React.FC = () => {
  const [expanded, setExpanded] = useState(false);

  const labelCls = `text-sm whitespace-nowrap transition-all duration-150 ${
    expanded ? "opacity-100 max-w-[160px]" : "opacity-0 max-w-0 overflow-hidden"
  }`;

  return (
    <aside
      className={`h-full bg-white rounded-2xl border border-slate-100 shadow-2xl flex flex-col flex-shrink-0 transition-all duration-200 ease-in-out overflow-hidden ${
        expanded ? "w-56" : "w-[60px]"
      }`}
      onMouseEnter={() => setExpanded(true)}
      onMouseLeave={() => setExpanded(false)}
    >
      {/* ── Brand header ── */}
      <div className="h-[60px] flex items-center px-3 border-b border-border flex-shrink-0 overflow-hidden">
        <div className="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center flex-shrink-0">
          <IcPeople />
        </div>
        <div
          className={`flex items-center justify-between flex-1 ml-2 transition-all duration-150 ${
            expanded ? "opacity-100" : "opacity-0 pointer-events-none"
          }`}
        >
          <div className="flex items-center gap-1 min-w-0">
            <span className="font-bold text-slate-800 text-sm whitespace-nowrap">Kaagazy</span>
            <IcChevronDown />
          </div>
          <div className="flex items-center gap-1">
            <button className="p-1 hover:bg-slate-100 rounded-lg transition-colors"><IcSearch /></button>
            <button className="p-1 hover:bg-slate-100 rounded-lg transition-colors"><IcLayout /></button>
          </div>
        </div>
      </div>

      {/* ── Nav items ── */}
      <nav className="flex-1 py-3 flex flex-col overflow-hidden">
        {NAV_TOP.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex items-center gap-3 mx-2 px-3 py-2.5 rounded-xl transition-colors ${
                isActive
                  ? "bg-slate-100 text-slate-900"
                  : "text-slate-900 hover:bg-slate-50"
              }`
            }
          >
            {({ isActive }) => (
              <>
                <span>{item.icon}</span>
                <span
                  className={`${labelCls} ${
                    item.bold ? "font-bold" : "font-medium"
                  } ${isActive ? "text-slate-900" : "text-slate-800"}`}
                >
                  {item.label}
                </span>
                {item.badge && expanded && (
                  <span className="ml-auto flex items-center gap-0.5 text-xs text-slate-400 whitespace-nowrap flex-shrink-0">
                    {item.badge}
                    <svg className="w-3 h-3" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                      <polyline points="6 9 12 15 18 9" />
                    </svg>
                  </span>
                )}
              </>
            )}
          </NavLink>
        ))}

        {/* ── + New action button ── */}
        <div className="mx-2 mt-3 mb-1">
          <button className={`w-full flex items-center justify-center py-3 rounded-2xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-900 transition-colors ${expanded ? "gap-2" : "gap-0"}`}>
            <IcPlus />
            <span
              className={`text-sm font-bold whitespace-nowrap transition-all duration-150 ${
                expanded ? "opacity-100 max-w-[80px]" : "opacity-0 max-w-0 overflow-hidden"
              }`}
            >
              New
            </span>
          </button>
        </div>

        {/* ── Kaagazy AI ── */}
        <NavLink
          to="/ai"
          className={({ isActive }) =>
            `flex items-center gap-3 mx-2 px-3 py-2.5 rounded-xl transition-colors ${
              isActive
                ? "bg-slate-100 text-slate-900"
                : "text-slate-900 hover:bg-slate-50"
            }`
          }
        >
          <IcAI />
          <span className={`${labelCls} font-medium text-slate-800`}>Kaagazy AI</span>
        </NavLink>
      </nav>

      {/* ── Settings ── */}
      <div className="border-t border-border py-3 flex-shrink-0">
        <button className="flex items-center gap-3 mx-2 px-3 py-2.5 rounded-xl text-slate-900 hover:bg-slate-50 transition-colors w-[calc(100%-1rem)]">
          <IcSettings />
          <span className={`${labelCls} font-medium text-slate-800`}>Settings</span>
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
