// src/components/appointments/BookAppointmentModal.tsx
// Modal for receptionist/admin to book a new appointment.
// Flow: pick doctor → pick/create slot → pick patient → submit.
import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { AppointmentAPI, isWaitlistEntry } from "../../services/appointment.service";
import { DoctorAPI } from "../../services/doctor.service";
import type { DoctorListItem } from "../../services/doctor.service";
import { PatientAPI } from "../../services/patient.service";
import type { PatientDbRecord } from "../../schemas/patient.schema";

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
  /** Pre-fill doctor (e.g. opened from doctor queue view) */
  prefillDoctorId?: string;
  /** Pre-fill date */
  prefillDate?: string;
}

/** Safely get a phone number from the patient record */
const getPhone = (p: PatientDbRecord): string =>
  p.contact_number ?? p.contact?.contact_number ?? "";

export const BookAppointmentModal: React.FC<Props> = ({
  isOpen,
  onClose,
  onSuccess,
  prefillDoctorId = "",
  prefillDate = "",
}) => {
  const navigate = useNavigate();
  const [step, setStep] = useState<"slot" | "patient">("slot");
  const [doctors, setDoctors] = useState<DoctorListItem[]>([]);
  const [patients, setPatients] = useState<PatientDbRecord[]>([]);
  const [slots, setSlots] = useState<import("../../services/appointment.service").AppointmentSlot[]>([]);

  // Form fields
  const [doctorId, setDoctorId] = useState(prefillDoctorId);
  const [date, setDate] = useState(prefillDate || new Date().toISOString().slice(0, 10));
  const [selectedSlotId, setSelectedSlotId] = useState("");
  const [patientId, setPatientId] = useState("");
  const [notes, setNotes] = useState("");
  const [patientSearch, setPatientSearch] = useState("");

  const [loading, setLoading] = useState(false);
  const [slotsLoading, setSlotsLoading] = useState(false);

  // Load doctors on open
  useEffect(() => {
    if (!isOpen) return;
    DoctorAPI.list({ is_active: true }).then(setDoctors).catch(() => {});
    PatientAPI.getAll().then(setPatients).catch(() => {});
  }, [isOpen]);

  // Load slots when doctor + date selected — auto-generated from doctor's schedule
  useEffect(() => {
    if (!doctorId || !date) { setSlots([]); return; }
    setSlotsLoading(true);
    const now = new Date();
    AppointmentAPI.listSlots({ doctor_id: doctorId, date: new Date(date).toISOString() })
      .then((all) => setSlots(all.filter(s => new Date(s.start_time) > now)))
      .catch(() => setSlots([]))
      .finally(() => setSlotsLoading(false));
  }, [doctorId, date]);

  const resetAndClose = () => {
    setStep("slot");
    setDoctorId(prefillDoctorId);
    setDate(prefillDate || new Date().toISOString().slice(0, 10));
    setSelectedSlotId("");
    setPatientId("");
    setNotes("");
    onClose();
  };

  const handleBook = async () => {
    if (!patientId) { toast.error("Select a patient"); return; }
    if (!selectedSlotId) { toast.error("Select a slot"); return; }
    setLoading(true);
    try {
      const result = await AppointmentAPI.book({
        patient_id: patientId,
        doctor_id: doctorId,
        slot_id: selectedSlotId,
        notes: notes || undefined,
      });
      if (isWaitlistEntry(result)) {
        toast.info(`Slot is full — added to waitlist at position #${result.position}`);
        onSuccess();
        resetAndClose();
      } else {
        onSuccess();
        resetAndClose();
        navigate(`/appointments/confirmation/${result.appointment_id}`);
      }
    } catch (e: any) {
      toast.error(e.message || "Failed to book appointment");
    } finally {
      setLoading(false);
    }
  };

  const filteredPatients = patients.filter((p) => {
    const q = patientSearch.toLowerCase();
    const phone = getPhone(p);
    return (
      !q ||
      `${p.first_name} ${p.last_name}`.toLowerCase().includes(q) ||
      phone.includes(q)
    );
  });

  const fmt = (iso: string) => {
    const d = new Date(iso);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 px-4">
      <div className="w-full max-w-lg bg-white rounded-2xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <h2 className="text-lg font-semibold text-slate-800">Book Appointment</h2>
          <button onClick={resetAndClose} className="text-slate-400 hover:text-slate-600 text-xl font-bold">×</button>
        </div>

        <div className="px-6 py-5 space-y-4 max-h-[70vh] overflow-y-auto">
          {step === "slot" && (
            <>
              {/* Doctor */}
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">Doctor *</label>
                <select
                  value={doctorId}
                  onChange={(e) => { setDoctorId(e.target.value); setSelectedSlotId(""); }}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-400"
                >
                  <option value="">Select doctor</option>
                  {doctors.map((d) => (
                    <option key={d.doctor_id} value={d.doctor_id}>
                      {d.name} — {d.specialization}
                    </option>
                  ))}
                </select>
              </div>

              {/* Date */}
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">Date *</label>
                <input
                  type="date"
                  value={date}
                  min={new Date().toISOString().slice(0, 10)}
                  onChange={(e) => { setDate(e.target.value); setSelectedSlotId(""); }}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-400"
                />
              </div>

              {/* Slot picker */}
              {doctorId && date && (
                <div>
                  <label className="text-xs font-medium text-slate-500 block mb-1">Available Slots *</label>

                  {slotsLoading ? (
                    <div className="space-y-2 py-1">
                      {[1, 2, 3].map(i => <div key={i} className="h-12 rounded-xl bg-slate-100 animate-pulse" />)}
                    </div>
                  ) : slots.length === 0 ? (
                    <p className="text-xs text-slate-400 py-2">No slots for this date. Ask an admin to set up a schedule for this doctor.</p>
                  ) : (
                    <div className="grid grid-cols-2 gap-2">
                      {slots.map((slot) => {
                        const full = slot.booked_count >= slot.capacity;
                        const disabled = slot.is_blocked || full;
                        const selected = selectedSlotId === slot.slot_id;
                        return (
                          <button
                            key={slot.slot_id}
                            onClick={() => !disabled && setSelectedSlotId(slot.slot_id)}
                            disabled={disabled}
                            className={`rounded-xl border px-3 py-2.5 text-left transition ${
                              selected
                                ? "border-cyan-500 bg-cyan-50 text-cyan-700 shadow-sm"
                                : disabled
                                ? "border-slate-200 bg-slate-100 text-slate-400 cursor-not-allowed"
                                : "border-slate-200 hover:border-cyan-300 hover:bg-cyan-50/50 text-slate-700"
                            }`}
                          >
                            <div className="text-sm font-semibold">{fmt(slot.start_time)}</div>
                            <div className="text-xs text-slate-400 mt-0.5">{fmt(slot.start_time)} – {fmt(slot.end_time)}</div>
                            <div className={`text-[11px] mt-1 font-medium ${slot.is_blocked ? "text-slate-400" : full ? "text-red-500" : "text-green-600"}`}>
                              {slot.is_blocked ? "Blocked" : full ? "Full" : `${slot.capacity - slot.booked_count} spot${slot.capacity - slot.booked_count !== 1 ? "s" : ""} left`}
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}

              {/* Notes */}
              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">Notes (optional)</label>
                <textarea
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={2}
                  placeholder="Reason for visit…"
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-cyan-400"
                />
              </div>

              <button
                disabled={!doctorId || !selectedSlotId}
                onClick={() => setStep("patient")}
                className="w-full bg-cyan-500 text-white py-2.5 rounded-xl font-medium text-sm hover:bg-cyan-600 disabled:opacity-40"
              >
                Next: Select Patient →
              </button>
            </>
          )}

          {step === "patient" && (
            <>
              <button onClick={() => setStep("slot")} className="text-xs text-slate-400 hover:text-slate-600 flex items-center gap-1 mb-2">
                ← Back to Slot
              </button>

              <div>
                <label className="block text-xs font-medium text-slate-500 mb-1">Search Patient</label>
                <input
                  type="text"
                  placeholder="Name or phone…"
                  value={patientSearch}
                  onChange={(e) => setPatientSearch(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-400"
                />
              </div>

              <div className="space-y-1 max-h-64 overflow-y-auto">
                {filteredPatients.slice(0, 30).map((p) => {
                  const pid = p.patient_id as string | undefined;
                  const phone = getPhone(p);
                  return (
                    <button
                      key={pid}
                      onClick={() => { if (pid) setPatientId(pid); }}
                      className={`w-full rounded-xl border px-4 py-2.5 text-left text-sm transition ${
                        patientId === pid
                          ? "border-cyan-500 bg-cyan-50 text-cyan-700"
                          : "border-slate-100 hover:border-cyan-200 text-slate-700"
                      }`}
                    >
                      <span className="font-medium">{p.first_name} {p.last_name}</span>
                      {phone && (
                        <span className="ml-2 text-xs text-slate-400">{phone}</span>
                      )}
                    </button>
                  );
                })}
                {filteredPatients.length === 0 && (
                  <p className="text-xs text-slate-400 py-2">No patients found.</p>
                )}
              </div>

              <button
                disabled={!patientId || loading}
                onClick={handleBook}
                className="w-full bg-cyan-500 text-white py-2.5 rounded-xl font-medium text-sm hover:bg-cyan-600 disabled:opacity-40"
              >
                {loading ? "Booking…" : "Confirm Booking"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};