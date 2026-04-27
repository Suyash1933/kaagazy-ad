import React, { useState, useRef, useEffect } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { useAddPatient } from "../../contexts/AddPatientContext";
import { useBookAppointment } from "../../contexts/BookAppointmentContext";
import {
  SearchIcon,
  MenuIcon,
  AnalyticsIcon,
  CalendarIcon,
  UsersIcon,
  StethoscopeIcon,
  CapsuleIcon,
  PlusIcon,
  SparklesIcon,
  SettingsIcon,
  ChevronDownIcon,
  PanelLeftIcon,
  KaagazyLogoIcon,
  HamburgerIcon,
  UserPlusIcon,
  ReceiptIcon,
  CircleDollarSignIcon,
} from "../icons";

interface NavItem {
  id: string;
  icon: React.ReactNode;
  label: string;
  path?: string;
  count?: number;
  bold?: boolean;
}

const navItems: NavItem[] = [
  { id: "dashboard",    icon: <MenuIcon />,        label: "Dashboard",    path: "/dashboard",    bold: true },
  { id: "diagnosis",    icon: <AnalyticsIcon />,   label: "Diagnosis",    path: "/start-visit" },
  { id: "appointments", icon: <CalendarIcon />,    label: "Appointments", path: "/appointments" },
  { id: "patients",     icon: <UsersIcon />,       label: "Patients",     path: "/patients",     bold: true },
  { id: "doctors",      icon: <StethoscopeIcon />, label: "Doctors",      path: "/doctors",      bold: true },
  { id: "pharmacy",     icon: <CapsuleIcon />,     label: "Pharmacy" },
];

const plusMenuItems = [
  { id: "create-bill",        icon: <ReceiptIcon />,         label: "Create Bill" },
  { id: "create-appointment", icon: <CalendarIcon />,        label: "Create Appointment" },
  { id: "add-patient",        icon: <UserPlusIcon />,        label: "Add Patient" },
  { id: "create-expense",     icon: <CircleDollarSignIcon />, label: "Create Expense" },
];

export const Sidebar: React.FC = () => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const [isPlusMenuOpen, setIsPlusMenuOpen] = useState(false);
  const [plusMenuPos, setPlusMenuPos] = useState({ top: 0, left: 0 });
  const desktopPlusBtnRef = useRef<HTMLButtonElement>(null);
  const mobilePlusBtnRef  = useRef<HTMLButtonElement>(null);
  const plusMenuRef = useRef<HTMLDivElement>(null);

  const navigate = useNavigate();
  const location = useLocation();
  const { openAddPatientModal }       = useAddPatient();
  const { openBookAppointmentModal }  = useBookAppointment();

  // Derive active item from current path
  const activeItem = (() => {
    const p = location.pathname;
    if (p.startsWith("/patients"))    return "patients";
    if (p.startsWith("/doctors") || p.startsWith("/roster")) return "doctors";
    if (p.startsWith("/start-visit") || p.startsWith("/90sdiagnosis") || p.startsWith("/soap") || p.startsWith("/continue-diagnosis")) return "diagnosis";
    if (p.startsWith("/appointments")) return "appointments";
    if (p === "/" || p === "/dashboard") return "dashboard";
    return "";
  })();

  // Close plus menu on outside click
  useEffect(() => {
    if (!isPlusMenuOpen) return;
    const handler = (e: MouseEvent) => {
      if (
        plusMenuRef.current && !plusMenuRef.current.contains(e.target as Node) &&
        desktopPlusBtnRef.current && !desktopPlusBtnRef.current.contains(e.target as Node) &&
        mobilePlusBtnRef.current && !mobilePlusBtnRef.current.contains(e.target as Node)
      ) {
        setIsPlusMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [isPlusMenuOpen]);

  const openPlusMenu = (btnRef: React.RefObject<HTMLButtonElement | null>) => {
    if (!btnRef.current) return;
    const rect = btnRef.current.getBoundingClientRect();
    const isDesktop = window.innerWidth >= 1024;
    if (isDesktop) {
      const sidebarW = isExpanded ? 240 : 72;
      const popupH   = 248;
      const top = Math.min(
        Math.max(rect.top + rect.height / 2 - popupH / 2, 16),
        window.innerHeight - popupH - 16
      );
      setPlusMenuPos({ top, left: sidebarW + 12 });
    } else {
      setPlusMenuPos({ top: window.innerHeight / 2 - 130, left: window.innerWidth / 2 - 144 });
    }
    setIsPlusMenuOpen((prev) => !prev);
  };

  const handlePlusMenuItemClick = (id: string) => {
    if (id === "add-patient")        openAddPatientModal();
    if (id === "create-appointment") openBookAppointmentModal();
    setIsPlusMenuOpen(false);
    setIsMobileOpen(false);
  };

  const handleNavItemClick = (item: NavItem) => {
    if (item.path) navigate(item.path);
    setIsMobileOpen(false);
  };

  const SidebarInner = ({
    expanded,
    plusBtnRef,
  }: {
    expanded: boolean;
    plusBtnRef: React.RefObject<HTMLButtonElement | null>;
  }) => (
    <div className="flex h-full flex-col">
      {/* Header / Logo */}
      <div className="flex items-center justify-between px-4 py-4 min-h-[64px]">
        {expanded ? (
          <>
            <div className="flex items-center gap-2 min-w-0">
              <span className="text-indigo-600 flex-shrink-0"><KaagazyLogoIcon /></span>
              <span className="font-semibold text-slate-900 text-[15px] truncate">Kaagazy</span>
              <span className="text-slate-400 flex-shrink-0"><ChevronDownIcon /></span>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0 ml-2">
              <button className="text-slate-500 hover:text-slate-800 transition-colors p-1 rounded-md hover:bg-slate-100">
                <SearchIcon />
              </button>
              <button
                onClick={() => setIsExpanded(false)}
                className="text-slate-500 hover:text-slate-800 transition-colors p-1 rounded-md hover:bg-slate-100"
                aria-label="Collapse sidebar"
              >
                <PanelLeftIcon />
              </button>
            </div>
          </>
        ) : (
          <button
            onClick={() => setIsExpanded(true)}
            className="mx-auto text-slate-500 hover:text-slate-800 transition-colors p-1 rounded-md hover:bg-slate-100"
            aria-label="Expand sidebar"
          >
            <PanelLeftIcon />
          </button>
        )}
      </div>

      {/* Nav items */}
      <nav className="flex flex-col gap-0.5 px-3 flex-1 overflow-y-auto">
        {navItems.map((item) => {
          const isActive   = activeItem === item.id;
          const isPatients = item.id === "patients";
          return (
            <button
              key={item.id}
              onClick={() => handleNavItemClick(item)}
              title={!expanded ? item.label : undefined}
              className={`flex items-center gap-3 w-full rounded-lg px-3 py-2.5 transition-all text-left
                ${isActive ? "bg-slate-100 text-slate-900" : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"}
                ${!expanded ? "justify-center" : ""}
              `}
            >
              <span className={`flex-shrink-0 ${isPatients ? "text-indigo-600" : isActive ? "text-slate-700" : "text-slate-500"}`}>
                {item.icon}
              </span>
              {expanded && (
                <>
                  <span className={`flex-1 text-sm truncate ${item.bold ? "font-semibold text-slate-900" : "font-normal"}`}>
                    {item.label}
                  </span>
                  {item.count !== undefined && (
                    <span className="flex items-center gap-0.5 text-slate-400 text-xs flex-shrink-0">
                      {item.count}<ChevronDownIcon />
                    </span>
                  )}
                </>
              )}
            </button>
          );
        })}

        {/* Plus / Add button */}
        <button
          ref={plusBtnRef}
          onClick={() => openPlusMenu(plusBtnRef)}
          title={!expanded ? "Add New" : undefined}
          className={`mt-1 flex items-center justify-center rounded-xl border border-slate-200 bg-white py-3 w-full text-slate-700 hover:bg-slate-50 active:bg-slate-100 transition-all shadow-sm ${
            !expanded ? "h-12 w-12 mx-auto" : ""
          } ${isPlusMenuOpen ? "border-indigo-300 bg-indigo-50" : ""}`}
        >
          <span className={`${isPlusMenuOpen ? "text-indigo-600" : "text-slate-600"}`}>
            <PlusIcon />
          </span>
        </button>

        {/* Kaagazy Ai */}
        <button
          title={!expanded ? "Kaagazy Ai" : undefined}
          className={`mt-1 flex items-center gap-3 w-full rounded-lg px-3 py-2.5 text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-all text-left ${!expanded ? "justify-center" : ""}`}
        >
          <span className="flex-shrink-0 text-slate-500"><SparklesIcon /></span>
          {expanded && <span className="text-sm font-normal truncate">Kaagazy Ai</span>}
        </button>
      </nav>

      {/* Settings at bottom */}
      <div className="px-3 pb-6 mt-auto">
        <button
          title={!expanded ? "Settings" : undefined}
          className={`flex items-center gap-3 w-full rounded-lg px-3 py-2.5 text-slate-500 hover:bg-slate-50 hover:text-slate-900 transition-all text-left ${!expanded ? "justify-center" : ""}`}
        >
          <span className="flex-shrink-0"><SettingsIcon /></span>
          {expanded && <span className="text-sm font-normal">Settings</span>}
        </button>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile hamburger */}
      <button
        onClick={() => setIsMobileOpen(true)}
        className="fixed left-4 top-4 z-40 flex h-10 w-10 items-center justify-center rounded-lg bg-white text-slate-600 shadow-md lg:hidden"
        aria-label="Open menu"
      >
        <HamburgerIcon />
      </button>

      {/* Mobile overlay */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
          onClick={() => { setIsMobileOpen(false); setIsPlusMenuOpen(false); }}
        />
      )}

      {/* Mobile/tablet drawer */}
      <aside
        className={`fixed left-0 top-0 z-50 h-full bg-white transition-transform duration-300 ease-in-out lg:hidden ${isMobileOpen ? "translate-x-0" : "-translate-x-full"}`}
        style={{ width: 240, boxShadow: "4px 0 24px 0 rgba(0,0,0,0.10)" }}
      >
        <SidebarInner expanded={true} plusBtnRef={mobilePlusBtnRef} />
      </aside>

      {/* Desktop sidebar */}
      <aside
        className="hidden lg:flex fixed left-0 top-0 h-full bg-white flex-col z-30 transition-all duration-300 ease-in-out"
        style={{ width: isExpanded ? 240 : 72, boxShadow: "2px 0 16px 0 rgba(0,0,0,0.06)" }}
      >
        <SidebarInner expanded={isExpanded} plusBtnRef={desktopPlusBtnRef} />
      </aside>

      {/* Plus menu popup */}
      {isPlusMenuOpen && (
        <>
          <div className="fixed inset-0 z-[60] lg:hidden" onClick={() => setIsPlusMenuOpen(false)} />
          <div
            ref={plusMenuRef}
            className="fixed z-[70] w-72 bg-white rounded-2xl overflow-hidden"
            style={{
              top: plusMenuPos.top,
              left: plusMenuPos.left,
              boxShadow: "0 8px 40px 0 rgba(0,0,0,0.14), 0 2px 8px 0 rgba(0,0,0,0.08)",
            }}
          >
            {plusMenuItems.map((item, index) => (
              <React.Fragment key={item.id}>
                <button
                  onClick={() => handlePlusMenuItemClick(item.id)}
                  className="flex w-full items-center gap-4 px-5 py-[18px] text-left hover:bg-slate-50 active:bg-slate-100 transition-colors"
                >
                  <span className="flex-shrink-0 text-slate-600">{item.icon}</span>
                  <span className="text-[15px] font-medium text-slate-800">{item.label}</span>
                </button>
                {index < plusMenuItems.length - 1 && <div className="mx-5 border-t border-slate-100" />}
              </React.Fragment>
            ))}
          </div>
        </>
      )}
    </>
  );
};

export default Sidebar;