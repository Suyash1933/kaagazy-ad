import React from "react";

type CheckboxProps = React.InputHTMLAttributes<HTMLInputElement> & {
  label: string;
};

export const Checkbox: React.FC<CheckboxProps> = ({
  label,
  className = "",
  ...rest
}) => {
  return (
    <label
      className={`flex items-center gap-2 text-xs text-text-muted ${className}`}
    >
      <input
        type="checkbox"
        className="h-4 w-4 rounded border-border text-brand focus:ring-brand"
        {...rest}
      />
      <span>{label}</span>
    </label>
  );
};
