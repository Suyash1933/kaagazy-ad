import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAddPatient } from "../../contexts/AddPatientContext";
import {
  SearchIcon,
  GridIcon,
  MenuIcon,
  AnalyticsIcon,
  CalendarIcon,
  UsersIcon,
  StethoscopeIcon,
  LinkIcon,
  PlusIcon,
  SparklesIcon,
  SettingsIcon,
  HamburgerIcon,
  CloseIcon,
} from "../icons";

interface NavItem {
  id: string;
  icon: React.ReactNode;
  label: string;
  href?: string;
}

interface SidebarProps {
  activeItem?: string;
}

const navItems: NavItem[] = [
  { id: "search", icon: <SearchIcon />, label: "Search" },
  { id: "dashboard", icon: <GridIcon />, label: "Dashboard" },
  { id: "menu", icon: <MenuIcon />, label: "Menu" },
  { id: "analytics", icon: <AnalyticsIcon />, label: "Analytics" },
  { id: "calendar", icon: <CalendarIcon />, label: "Calendar" },
  { id: "add", icon: <PlusIcon />, label: "Add New" },
  { id: "patients", icon: <UsersIcon />, label: "Patients" },
  { id: "doctors", icon: <StethoscopeIcon />, label: "Doctors" },
  { id: "links", icon: <LinkIcon />, label: "Links" },
  { id: "ai", icon: <SparklesIcon />, label: "AI Assistant" },
];

export const Sidebar: React.FC<SidebarProps> = ({ activeItem = "patients" }) => {
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const navigate = useNavigate();
  const { openAddPatientModal } = useAddPatient();

  const handleItemClick = (id: string) => {
    if (id === "patients") {
      navigate("/patients");
    } else if (id === "add") {
      openAddPatientModal();
    }
    setIsMobileOpen(false);
  };

  const SidebarContent = () => (
    <div className="flex h-full flex-col items-center justify-between px-3 py-8">
      {/* Main Navigation */}
      <nav className="flex flex-col items-center gap-3">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => handleItemClick(item.id)}
            className={`flex h-12 w-12 items-center justify-center rounded-xl transition-all hover:bg-slate-100 ${
              activeItem === item.id
                ? "bg-cyan-50 text-blue-600"
                : "text-slate-500 hover:text-slate-900"
            }`}
            title={item.label}
          >
            <span className="scale-110">{item.icon}</span>
          </button>
        ))}
      </nav>

      {/* Settings at bottom */}
      <button
        onClick={() => handleItemClick("settings")}
        className={`flex h-12 w-12 items-center justify-center rounded-xl transition-all hover:bg-slate-100 ${
          activeItem === "settings"
            ? "bg-cyan-50 text-blue-600"
            : "text-slate-500 hover:text-slate-900"
        }`}
        title="Settings"
      >
        <span className="scale-110"><SettingsIcon /></span>
      </button>
    </div>
  );

  return (
    <>
      {/* Mobile hamburger button */}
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
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setIsMobileOpen(false)}
        />
      )}

      {/* Mobile sidebar */}
      <aside
        className={`fixed left-0 top-0 z-50 h-full w-[76px] transform bg-white transition-transform lg:hidden ${
          isMobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
        style={{
          boxShadow: "0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A",
        }}
      >
        <button
          onClick={() => setIsMobileOpen(false)}
          className="absolute right-2 top-4 flex h-8 w-8 items-center justify-center rounded-full text-slate-600 hover:bg-slate-100"
          aria-label="Close menu"
        >
          <CloseIcon />
        </button>
        <SidebarContent />
      </aside>

      {/* Desktop sidebar */}
      <aside
        className="fixed left-4 top-1/2 z-30 hidden h-auto max-h-[calc(100vh-4rem)] w-[76px] -translate-y-1/2 rounded-3xl bg-white lg:block"
        style={{
          boxShadow: "0px 4px 6px -4px #0000001A, 0px 10px 15px -3px #0000001A",
        }}
      >
        <SidebarContent />
      </aside>
    </>
  );
};

export default Sidebar;
