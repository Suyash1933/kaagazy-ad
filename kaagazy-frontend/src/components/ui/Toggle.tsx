import React from "react";

interface ToggleProps {
  enabled: boolean;
  onToggle: () => void;
}

export const Toggle: React.FC<ToggleProps> = ({ enabled, onToggle }) => (
  <button
    type="button"
    onClick={onToggle}
    className={`relative h-5 w-8 rounded-full transition-colors ${enabled ? 'bg-slate-800' : 'bg-gray-300'}`}
  >
    <div className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition-transform ${enabled ? 'translate-x-3.5' : 'translate-x-0.5'}`} />
  </button>
);

export default Toggle;
