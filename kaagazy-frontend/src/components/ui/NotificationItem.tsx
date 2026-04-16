import React from "react";
import { Toggle } from "./Toggle";

interface NotificationItemProps {
  title: string;
  description: string;
  enabled: boolean;
  onToggle: () => void;
}

export const NotificationItem: React.FC<NotificationItemProps> = ({
  title,
  description,
  enabled,
  onToggle
}) => (
  <div className="flex items-center justify-between rounded-xl border border-cyan-100 bg-white/50 px-5 py-5">
    <div>
      <p className="text-base font-medium text-slate-700">{title}</p>
      <p className="text-sm text-slate-500">{description}</p>
    </div>
    <Toggle enabled={enabled} onToggle={onToggle} />
  </div>
);

export default NotificationItem;
