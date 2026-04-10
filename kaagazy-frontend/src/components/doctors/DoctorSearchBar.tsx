import React, { useRef, useState, useEffect } from "react";

// TODO(API): departmentOptions should be fetched from GET /doctors/departments
// or derived from the doctor list (unique department values).
// For Phase 1 the parent derives them from the mock data array.

interface DoctorSearchBarProps {
  searchQuery: string;
  onSearchChange: (value: string) => void;
  departmentFilter: string;
  onDepartmentChange: (value: string) => void;
  statusFilter: string;
  onStatusChange: (value: string) => void;
  departmentOptions: string[];
}

const STATUS_OPTIONS = [
  { value: "all",     label: "All Status"  },
  { value: "present", label: "Present"     },
  { value: "break",   label: "Break"       },
  { value: "leave",   label: "On Leave"    },
  { value: "off",     label: "Off Today"   },
];

const FilterDropdown: React.FC<{
  value: string;
  options: { value: string; label: string }[];
  onChange: (v: string) => void;
  placeholder: string;
}> = ({ value, options, onChange, placeholder }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [open]);

  const selected = options.find((o) => o.value === value);

  return (
    <div ref={ref} className="relative flex-shrink-0">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="h-10 flex items-center gap-2 px-3.5 bg-white border border-slate-200 rounded-xl text-sm text-slate-700 hover:border-slate-300 transition-colors min-w-[150px]"
      >
        <span className="flex-1 text-left truncate">
          {selected?.label ?? placeholder}
        </span>
        <svg
          className={`w-4 h-4 text-slate-400 flex-shrink-0 transition-transform ${open ? "rotate-180" : ""}`}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="m6 9 6 6 6-6"/>
        </svg>
      </button>
      {open && (
        <div className="absolute top-full left-0 mt-1 z-20 bg-white border border-slate-200 rounded-xl shadow-lg py-1 min-w-[170px] max-h-60 overflow-y-auto">
          {options.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => { onChange(opt.value); setOpen(false); }}
              className={`w-full text-left px-3 py-2 text-sm transition-colors hover:bg-slate-50 ${
                opt.value === value ? "text-indigo-600 font-semibold" : "text-slate-700"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

const DoctorSearchBar: React.FC<DoctorSearchBarProps> = ({
  searchQuery,
  onSearchChange,
  departmentFilter,
  onDepartmentChange,
  statusFilter,
  onStatusChange,
  departmentOptions,
}) => {
  const deptOptions = [
    { value: "all", label: "All Departments" },
    ...departmentOptions.map((d) => ({ value: d, label: d })),
  ];

  return (
    <div className="flex items-center gap-3 flex-wrap">
      {/* Search input */}
      <div className="flex-1 min-w-[220px] relative">
        <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="11" cy="11" r="8"/>
            <path d="m21 21-4.3-4.3"/>
          </svg>
        </span>
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search by name, specialization, or department..."
          className="w-full h-10 pl-9 pr-4 bg-white border border-slate-200 rounded-xl text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400 transition-colors"
        />
      </div>

      {/* Department filter */}
      <FilterDropdown
        value={departmentFilter}
        options={deptOptions}
        onChange={onDepartmentChange}
        placeholder="All Departments"
      />

      {/* Status filter */}
      <FilterDropdown
        value={statusFilter}
        options={STATUS_OPTIONS}
        onChange={onStatusChange}
        placeholder="All Status"
      />
    </div>
  );
};

export default DoctorSearchBar;
