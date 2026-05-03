import React, { useState, useEffect, useCallback } from "react";
import {
  AllergyAPI,
  AllergyApiError,
  AllergyCreate,
  AllergyReactionType,
  AllergyResponse,
  AllergySeverity,
  DrugCheckConflict,
  DrugCheckResult,
} from "../services/allergy.service";

// ─── Icons ────────────────────────────────────────────────────────────────────

const IcShield = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
  </svg>
);

const IcPlus = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
  </svg>
);

const IcPencil = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
  </svg>
);

const IcTrash = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polyline points="3 6 5 6 21 6" /><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
    <path d="M10 11v6" /><path d="M14 11v6" /><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
  </svg>
);

const IcWarning = () => (
  <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
    <line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
  </svg>
);

const IcCheck = () => (
  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
    <polyline points="20 6 9 17 4 12" />
  </svg>
);

// ─── Severity config ──────────────────────────────────────────────────────────

const SEVERITY_BADGE: Record<AllergySeverity, string> = {
  "Life-Threatening": "text-red-700 bg-red-100 border-red-300",
  "Severe":           "text-orange-700 bg-orange-100 border-orange-200",
  "Moderate":         "text-amber-700 bg-amber-50 border-amber-200",
  "Mild":             "text-yellow-700 bg-yellow-50 border-yellow-200",
};

const REACTION_TYPE_LABEL: Record<AllergyReactionType, string> = {
  Drug:          "Drug",
  Food:          "Food",
  Environmental: "Environmental",
  Contact:       "Contact",
};

const SEVERITIES: AllergySeverity[] = ["Mild", "Moderate", "Severe", "Life-Threatening"];
const REACTION_TYPES: AllergyReactionType[] = ["Drug", "Food", "Environmental", "Contact"];

// ─── Empty form state ─────────────────────────────────────────────────────────

const EMPTY_FORM: AllergyCreate = {
  allergen: "",
  severity: "Mild",
  reaction_type: undefined,
  reaction: "",
  notes: "",
};

// ─── Sub-components ───────────────────────────────────────────────────────────

interface AllergyRowProps {
  allergy: AllergyResponse;
  onEdit: () => void;
  onDelete: () => void;
  isDeleting: boolean;
}

const AllergyRow: React.FC<AllergyRowProps> = ({ allergy, onEdit, onDelete, isDeleting }) => (
  <div
    className={`flex items-start gap-3 py-3 ${allergy.is_life_threatening ? "border-l-2 border-red-400 pl-3 -ml-3" : ""}`}
  >
    <div className="flex-1 min-w-0">
      <div className="flex items-center gap-2 flex-wrap">
        <p className="text-sm font-semibold text-slate-800 leading-tight">{allergy.allergen}</p>
        <span className={`text-[11px] font-semibold border rounded-full px-2 py-0.5 leading-none ${SEVERITY_BADGE[allergy.severity]}`}>
          {allergy.severity}
        </span>
        {allergy.reaction_type && (
          <span className="text-[11px] font-medium text-slate-500 bg-slate-100 rounded-full px-2 py-0.5 leading-none">
            {REACTION_TYPE_LABEL[allergy.reaction_type]}
          </span>
        )}
      </div>
      {allergy.reaction && (
        <p className="text-xs text-slate-500 mt-0.5 leading-snug">{allergy.reaction}</p>
      )}
    </div>

    <div className="flex items-center gap-1 flex-shrink-0">
      <button
        onClick={onEdit}
        className="p-1.5 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
        title="Edit"
      >
        <IcPencil />
      </button>
      <button
        onClick={onDelete}
        disabled={isDeleting}
        className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors disabled:opacity-40"
        title="Delete"
      >
        <IcTrash />
      </button>
    </div>
  </div>
);

// ─── Inline form ──────────────────────────────────────────────────────────────

interface AllergyFormProps {
  initial: AllergyCreate;
  onSave: (data: AllergyCreate) => Promise<void>;
  onCancel: () => void;
  saving: boolean;
  error: string | null;
}

const AllergyForm: React.FC<AllergyFormProps> = ({ initial, onSave, onCancel, saving, error }) => {
  const [form, setForm] = useState<AllergyCreate>(initial);

  const set = <K extends keyof AllergyCreate>(key: K) =>
    (val: AllergyCreate[K]) => setForm(prev => ({ ...prev, [key]: val }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.allergen.trim()) return;
    await onSave(form);
  };

  const fieldBase =
    "w-full text-sm text-slate-700 bg-slate-100 rounded-xl px-3 py-2 outline-none focus:ring-2 focus:ring-cyan-300 transition-shadow placeholder:text-slate-400";
  const selectBase = fieldBase + " cursor-pointer";

  return (
    <form onSubmit={handleSubmit} className="mt-3 flex flex-col gap-2.5 bg-slate-50 rounded-2xl border border-slate-100 p-3">
      {/* Allergen */}
      <input
        type="text"
        placeholder="Allergen name *"
        value={form.allergen}
        onChange={e => set("allergen")(e.target.value)}
        required
        className={fieldBase}
        autoFocus
      />

      <div className="flex gap-2">
        {/* Severity */}
        <select
          value={form.severity}
          onChange={e => set("severity")(e.target.value as AllergySeverity)}
          className={selectBase + " flex-1"}
        >
          {SEVERITIES.map(s => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>

        {/* Reaction type */}
        <select
          value={form.reaction_type ?? ""}
          onChange={e =>
            set("reaction_type")(e.target.value ? (e.target.value as AllergyReactionType) : undefined)
          }
          className={selectBase + " flex-1"}
        >
          <option value="">Type (opt.)</option>
          {REACTION_TYPES.map(r => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </div>

      {/* Reaction description */}
      <input
        type="text"
        placeholder="Reaction description (optional)"
        value={form.reaction ?? ""}
        onChange={e => set("reaction")(e.target.value || undefined)}
        className={fieldBase}
      />

      {/* Notes */}
      <input
        type="text"
        placeholder="Notes (optional)"
        value={form.notes ?? ""}
        onChange={e => set("notes")(e.target.value || undefined)}
        className={fieldBase}
      />

      {error && (
        <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-xl px-3 py-2">{error}</p>
      )}

      <div className="flex gap-2 justify-end">
        <button
          type="button"
          onClick={onCancel}
          className="px-4 py-1.5 rounded-xl border border-slate-200 text-xs font-medium text-slate-600 hover:bg-slate-100 transition-colors"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={saving || !form.allergen.trim()}
          className="flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-cyan-500 hover:bg-cyan-600 text-white text-xs font-semibold transition-colors disabled:opacity-50"
        >
          {saving ? (
            <>Saving…</>
          ) : (
            <><IcCheck />Save</>
          )}
        </button>
      </div>
    </form>
  );
};

// ─── Main Panel ───────────────────────────────────────────────────────────────

interface AllergiesPanelProps {
  patientId: string;
}

const AllergiesPanel: React.FC<AllergiesPanelProps> = ({ patientId }) => {
  const [allergies, setAllergies] = useState<AllergyResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const [showAddForm, setShowAddForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [formSaving, setFormSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [drugInput, setDrugInput] = useState("");
  const [drugChecking, setDrugChecking] = useState(false);
  const [drugResult, setDrugResult] = useState<DrugCheckResult | null>(null);
  const [drugError, setDrugError] = useState<string | null>(null);

  const handleDrugCheck = async () => {
    const name = drugInput.trim();
    if (!name) return;
    setDrugChecking(true);
    setDrugResult(null);
    setDrugError(null);
    try {
      const result = await AllergyAPI.checkDrug(patientId, name);
      setDrugResult(result);
    } catch (e) {
      setDrugError(e instanceof AllergyApiError ? e.message : "Check failed");
    } finally {
      setDrugChecking(false);
    }
  };

  const lifeThreateningCount = allergies.filter(a => a.is_life_threatening).length;

  const load = useCallback(async () => {
    if (!patientId) {
      setLoading(false);
      return;
    }
    try {
      const data = await AllergyAPI.list(patientId);
      setAllergies(data);
      setFetchError(null);
    } catch (e) {
      if (e instanceof AllergyApiError && e.statusCode === 404) {
        // Patient doesn't exist in DB yet — treat as no allergies rather than an error
        setAllergies([]);
        setFetchError(null);
      } else {
        setFetchError(e instanceof AllergyApiError ? e.message : "Failed to load allergies");
      }
    } finally {
      setLoading(false);
    }
  }, [patientId]);

  useEffect(() => {
    load();
  }, [load]);

  const handleAdd = async (data: AllergyCreate) => {
    setFormSaving(true);
    setFormError(null);
    try {
      const created = await AllergyAPI.create(patientId, data);
      setAllergies(prev => [created, ...prev]);
      setShowAddForm(false);
    } catch (e) {
      setFormError(e instanceof AllergyApiError ? e.message : "Failed to save");
    } finally {
      setFormSaving(false);
    }
  };

  const handleEdit = async (allergyId: string, data: AllergyCreate) => {
    setFormSaving(true);
    setFormError(null);
    try {
      const updated = await AllergyAPI.update(patientId, allergyId, data);
      setAllergies(prev => prev.map(a => a.allergy_id === allergyId ? updated : a));
      setEditingId(null);
    } catch (e) {
      setFormError(e instanceof AllergyApiError ? e.message : "Failed to save");
    } finally {
      setFormSaving(false);
    }
  };

  const handleDelete = async (allergyId: string) => {
    setDeletingId(allergyId);
    try {
      await AllergyAPI.delete(patientId, allergyId);
      setAllergies(prev => prev.filter(a => a.allergy_id !== allergyId));
    } catch { /* silent — could show toast */ }
    finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-100 shadow-sm px-4 pt-4 pb-3">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-red-50 flex items-center justify-center text-red-500">
            <IcShield />
          </div>
          <h2 className="text-[15px] font-bold text-slate-900">Allergies</h2>
          {allergies.length > 0 && (
            <span className="text-xs font-semibold text-slate-500 bg-slate-100 rounded-full px-2 py-0.5 leading-none">
              {allergies.length}
            </span>
          )}
        </div>
        {!showAddForm && !editingId && (
          <button
            onClick={() => setShowAddForm(true)}
            className="flex items-center gap-1.5 px-4 py-1.5 rounded-xl text-white text-sm font-semibold shadow-sm hover:opacity-90 transition-opacity bg-gradient-to-br from-blue-500 to-sky-400"
          >
            <IcPlus /> Add
          </button>
        )}
      </div>

      {/* Life-threatening banner */}
      {lifeThreateningCount > 0 && (
        <div className="flex items-center gap-2 bg-red-600 text-white rounded-xl px-3 py-2.5 mb-3 text-xs font-semibold">
          <IcWarning />
          <span>
            {lifeThreateningCount === 1
              ? "1 Life-Threatening Allergy on Record"
              : `${lifeThreateningCount} Life-Threatening Allergies on Record`}
          </span>
        </div>
      )}

      {/* Loading / error states */}
      {loading && (
        <p className="text-xs text-slate-400 text-center py-4">Loading…</p>
      )}
      {!loading && fetchError && (
        <p className="text-xs text-red-500 text-center py-4">{fetchError}</p>
      )}

      {/* Allergy list */}
      {!loading && !fetchError && allergies.length === 0 && !showAddForm && (
        <p className="text-xs text-slate-400 text-center py-4">No allergies recorded</p>
      )}

      {!loading && !fetchError && allergies.map((allergy, i) => (
        <div key={allergy.allergy_id}>
          {editingId === allergy.allergy_id ? (
            <div className="py-2">
              <AllergyForm
                initial={{
                  allergen: allergy.allergen,
                  severity: allergy.severity,
                  reaction_type: allergy.reaction_type ?? undefined,
                  reaction: allergy.reaction ?? "",
                  notes: allergy.notes ?? "",
                }}
                onSave={data => handleEdit(allergy.allergy_id, data)}
                onCancel={() => { setEditingId(null); setFormError(null); }}
                saving={formSaving}
                error={formError}
              />
            </div>
          ) : (
            <div className={i < allergies.length - 1 || showAddForm ? "border-b border-slate-100" : ""}>
              <AllergyRow
                allergy={allergy}
                onEdit={() => { setShowAddForm(false); setFormError(null); setEditingId(allergy.allergy_id); }}
                onDelete={() => handleDelete(allergy.allergy_id)}
                isDeleting={deletingId === allergy.allergy_id}
              />
            </div>
          )}
        </div>
      ))}

      {/* Add form */}
      {showAddForm && (
        <AllergyForm
          initial={EMPTY_FORM}
          onSave={handleAdd}
          onCancel={() => { setShowAddForm(false); setFormError(null); }}
          saving={formSaving}
          error={formError}
        />
      )}

      {/* Drug–Allergy Check */}
      <div className="mt-4 pt-3 border-t border-slate-100">
        <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
          Drug Interaction Check
        </p>
        <div className="flex gap-2">
          <input
            type="text"
            value={drugInput}
            onChange={e => { setDrugInput(e.target.value); setDrugResult(null); setDrugError(null); }}
            onKeyDown={e => e.key === "Enter" && handleDrugCheck()}
            placeholder="Enter drug name (e.g. Penicillin)"
            className="flex-1 text-xs border border-slate-200 rounded-lg px-3 py-2 outline-none focus:border-cyan-400 focus:ring-1 focus:ring-cyan-200"
          />
          <button
            onClick={handleDrugCheck}
            disabled={drugChecking || !drugInput.trim()}
            className="px-3 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-600 disabled:opacity-40 text-white text-xs font-semibold transition-colors whitespace-nowrap"
          >
            {drugChecking ? "Checking…" : "Check"}
          </button>
        </div>

        {drugError && (
          <p className="mt-2 text-xs text-red-500">{drugError}</p>
        )}

        {drugResult && !drugResult.has_conflict && (
          <div className="mt-2 flex items-center gap-1.5 text-xs text-emerald-600 font-medium">
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2.5} viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
            No known allergy conflicts for <strong className="ml-0.5">{drugResult.drug_name}</strong>
          </div>
        )}

        {drugResult && drugResult.has_conflict && (
          <div className="mt-2 space-y-1.5">
            <p className="text-xs font-semibold text-red-600">
              ⚠ {drugResult.conflicts.length} conflict{drugResult.conflicts.length > 1 ? "s" : ""} found for <em>{drugResult.drug_name}</em>
            </p>
            {drugResult.conflicts.map((c: DrugCheckConflict) => (
              <div
                key={c.allergy_id}
                className={`flex items-start gap-2 rounded-lg px-3 py-2 text-xs ${
                  c.is_life_threatening
                    ? "bg-red-50 border border-red-200 text-red-700"
                    : "bg-amber-50 border border-amber-200 text-amber-700"
                }`}
              >
                <span className="font-semibold mt-0.5">{c.allergen}</span>
                <span className={`shrink-0 rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                  c.is_life_threatening ? "bg-red-600 text-white" : "bg-amber-400 text-white"
                }`}>
                  {c.severity}
                </span>
                {c.reaction && <span className="text-slate-500 truncate">{c.reaction}</span>}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default AllergiesPanel;
