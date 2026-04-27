import React, { useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "react-toastify";
import { AppointmentAPI } from "../../services/appointment.service";
import type { AppointmentListItem, AppointmentStatus } from "../../services/appointment.service";
import { AppointmentStatusBadge } from "./AppointmentStatusBadge";
import { CancelAppointmentModal } from "./CancelAppointmentModal";
import { RescheduleAppointmentModal } from "./RescheduleAppointmentModal";

interface Props {
  appointment: AppointmentListItem & {
    patient_name?: string;
    patient_display_id?: string;
    doctor_name?: string;
    slot_start?: string;
    slot_end?: string;
  };
  /** Current user role — controls which action buttons are visible */
  userRole?: "receptionist" | "doctor" | "admin";
  onRefresh: () => void;
}

const fmt = (iso?: string) => {
  if (!iso) return "—";
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
};

// Which transitions each role can trigger
const canConfirm   = (role?: string) => role === "receptionist" || role === "admin";
const canCheckin   = (role?: string) => role === "receptionist" || role === "admin";
const canCancel    = (role?: string) => role === "receptionist" || role === "admin";
const canReschedule= (role?: string) => role === "receptionist" || role === "admin";
const canComplete  = (role?: string) => role === "doctor"       || role === "admin";
const canNoShow    = (role?: string) => role === "doctor"       || role === "admin";

// Valid next transitions per current status
const TRANSITIONS: Record<AppointmentStatus, AppointmentStatus[]> = {
  scheduled:   ["confirmed", "cancelled"],
  confirmed:   ["in_progress", "cancelled", "no_show"],
  in_progress: ["completed"],
  completed:   [],
  cancelled:   [],
  no_show:     [],
};

export const AppointmentCard: React.FC<Props> = ({ appointment, userRole, onRefresh }) => {
  const { appointment_id, status, patient_name, patient_display_id, doctor_name, slot_start, slot_end, doctor_id, notes, arrived_at } = appointment;
  const [loadingAction, setLoadingAction] = useState<string | null>(null);
  const [showCancel, setShowCancel] = useState(false);
  const [showReschedule, setShowReschedule] = useState(false);

  const validNext = TRANSITIONS[status] ?? [];

  const doAction = async (action: string, fn: () => Promise<unknown>) => {
    setLoadingAction(action);
    try {
      await fn();
      toast.success(`Appointment ${action}`);
      onRefresh();
    } catch (e: any) {
      toast.error(e.message || `Failed to ${action} appointment`);
    } finally {
      setLoadingAction(null);
    }
  };

  const isTerminal = status === "completed" || status === "cancelled" || status === "no_show";

  return (
    <>
      <div className="bg-white rounded-2xl border border-slate-100 shadow-sm px-5 py-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between hover:shadow-md transition-shadow">
        {/* Left: time + names */}
        <div className="flex items-start gap-4 min-w-0">
          {/* Time block */}
          <div className="flex-shrink-0 w-20 text-center">
            <div className="text-base font-bold text-slate-800">{fmt(slot_start)}</div>
            <div className="text-xs text-slate-400">{fmt(slot_end)}</div>
          </div>

          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-sm font-semibold text-slate-800 truncate">
                {patient_name ?? "Unknown Patient"}
              </span>
              {(patient_display_id || !patient_name) && (
                <span className="text-[11px] text-slate-400 font-mono flex-shrink-0">
                  {patient_display_id ?? appointment.patient_id.slice(0, 8).toUpperCase()}
                </span>
              )}
              <AppointmentStatusBadge status={status} size="sm" />
            </div>
            <div className="text-xs text-slate-400 mt-0.5 truncate">
              {doctor_name ?? "—"}
              {notes && <span className="ml-2 italic">"{notes}"</span>}
            </div>
            {arrived_at && (
              <div className="text-xs text-amber-600 mt-0.5">
                Arrived {fmt(arrived_at)}
              </div>
            )}
          </div>
        </div>

        {/* Right: action buttons + view link */}
        <div className="flex flex-wrap gap-2 flex-shrink-0 items-center">
          <Link
            to={`/appointments/confirmation/${appointment_id}`}
            className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-slate-500 hover:bg-slate-200 transition"
          >
            View
          </Link>
          {!isTerminal && (
            <>
              {validNext.includes("confirmed") && canConfirm(userRole) && (
                <button
                  onClick={() => doAction("confirmed", () => AppointmentAPI.confirm(appointment_id))}
                  disabled={!!loadingAction}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-cyan-500 text-white hover:bg-cyan-600 disabled:opacity-40 transition"
                >
                  {loadingAction === "confirmed" ? "…" : "Confirm"}
                </button>
              )}
              {validNext.includes("in_progress") && canCheckin(userRole) && (
                <button
                  onClick={() => doAction("checked in", () => AppointmentAPI.checkin(appointment_id))}
                  disabled={!!loadingAction}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-amber-500 text-white hover:bg-amber-600 disabled:opacity-40 transition"
                >
                  {loadingAction === "checked in" ? "…" : "Check In"}
                </button>
              )}
              {validNext.includes("completed") && canComplete(userRole) && (
                <button
                  onClick={() => doAction("completed", () => AppointmentAPI.complete(appointment_id))}
                  disabled={!!loadingAction}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-green-500 text-white hover:bg-green-600 disabled:opacity-40 transition"
                >
                  {loadingAction === "completed" ? "…" : "Complete"}
                </button>
              )}
              {validNext.includes("no_show") && canNoShow(userRole) && (
                <button
                  onClick={() => doAction("no-show", () => AppointmentAPI.noShow(appointment_id))}
                  disabled={!!loadingAction}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-red-100 text-red-600 hover:bg-red-200 disabled:opacity-40 transition"
                >
                  {loadingAction === "no-show" ? "…" : "No Show"}
                </button>
              )}
              {status !== "in_progress" && canReschedule(userRole) && doctor_id && (
                <button
                  onClick={() => setShowReschedule(true)}
                  disabled={!!loadingAction}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-slate-600 hover:bg-slate-200 disabled:opacity-40 transition"
                >
                  Reschedule
                </button>
              )}
              {validNext.includes("cancelled") && canCancel(userRole) && (
                <button
                  onClick={() => setShowCancel(true)}
                  disabled={!!loadingAction}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-100 text-red-500 hover:bg-red-50 disabled:opacity-40 transition"
                >
                  Cancel
                </button>
              )}
            </>
          )}
        </div>
      </div>

      <CancelAppointmentModal
        isOpen={showCancel}
        appointmentId={appointment_id}
        onClose={() => setShowCancel(false)}
        onSuccess={() => { setShowCancel(false); onRefresh(); }}
      />

      <RescheduleAppointmentModal
        isOpen={showReschedule}
        appointmentId={appointment_id}
        doctorId={doctor_id ?? ""}
        currentSlotId={appointment.slot_id}
        currentSlotStart={slot_start}
        onClose={() => setShowReschedule(false)}
        onSuccess={() => { setShowReschedule(false); onRefresh(); }}
      />
    </>
  );
};