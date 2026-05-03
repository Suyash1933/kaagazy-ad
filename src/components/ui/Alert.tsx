import React from "react";

type AlertProps = {
  type?: "error" | "success" | "info";
  message: string;
};

export const Alert: React.FC<AlertProps> = ({
  type = "error",
  message,
}) => {
  const styles: Record<string, string> = {
    error: "bg-danger-light text-danger border-danger",
    success: "bg-green-50 text-green-700 border-green-400",
    info: "bg-blue-50 text-blue-700 border-blue-400",
  };

  return (
    <div
      className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs ${styles[type]}`}
    >
      <span>{message}</span>
    </div>
  );
};
