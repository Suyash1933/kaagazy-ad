import React from "react";

type TextInputProps = React.InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  error?: string;
};

export const TextInput: React.FC<TextInputProps> = ({
  label,
  error,
  className = "",
  ...rest
}) => {
  return (
    <div className="flex flex-col gap-1">
      <label className="text-xs font-medium text-text-muted">
        {label}
      </label>
      <input
        className={`w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-text outline-none ring-0 focus:border-brand focus:ring-1 focus:ring-brand ${className}`}
        {...rest}
      />
      {error && (
        <p className="mt-0.5 text-xs text-danger">{error}</p>
      )}
    </div>
  );
};
