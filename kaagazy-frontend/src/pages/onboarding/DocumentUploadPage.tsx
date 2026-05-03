import React, { useState, useRef, useCallback, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { OnboardingAPI, DocumentPresignedUrlSet, PresignedUrlEntry } from "../../services/onboarding.service";

/* ------------------------------------------------------------------ */
/*  Types                                                              */
/* ------------------------------------------------------------------ */

type DocumentId = "aadhar" | "medReg" | "medDegree" | "experience";

type UploadStatus = "pending" | "selected" | "uploading" | "uploaded" | "error";

const URL_TO_DOC_ID: Record<string, DocumentId> = {
  doc_aadhar_url: "aadhar",
  doc_medical_registration_url: "medReg",
  doc_medical_degree_url: "medDegree",
  doc_experience_url: "experience",
};

interface DocumentMeta {
  id: DocumentId;
  label: string;
  required: boolean;
  description: string;
}

interface UploadedFile {
  file: File | null;
  url?: string;
  s3Key?: string;
  fileName?: string;
  status: UploadStatus;
  progress: number;
}

/* ------------------------------------------------------------------ */
/*  Constants                                                          */
/* ------------------------------------------------------------------ */

const DOCUMENTS: DocumentMeta[] = [
  {
    id: "aadhar",
    label: "Aadhar Card",
    required: true,
    description: "Required • PDF or Image (Max 5MB)",
  },
  {
    id: "medReg",
    label: "Medical Registration Certificate",
    required: true,
    description: "Required • PDF or Image (Max 5MB)",
  },
  {
    id: "medDegree",
    label: "Medical Degree Certificate",
    required: true,
    description: "Required • PDF or Image (Max 5MB)",
  },
  {
    id: "experience",
    label: "Experience Certificate (Optional)",
    required: false,
    description: "Optional • PDF or Image (Max 5MB)",
  },
];

const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5 MB
const ACCEPTED_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
  "image/jpg",
  "image/webp",
];

/* ------------------------------------------------------------------ */
/*  SVG Icons                                                          */
/* ------------------------------------------------------------------ */

const ShieldIcon: React.FC<{ className?: string }> = ({ className }) => (
  <svg
    className={className}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth={1.5}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
  </svg>
);

const UploadCloudIcon: React.FC<{ className?: string }> = ({ className }) => (
  <svg
    className={className}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth={1.5}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
    <polyline points="17 8 12 3 7 8" />
    <line x1="12" y1="3" x2="12" y2="15" />
  </svg>
);

const CheckCircleIcon: React.FC<{ className?: string }> = ({ className }) => (
  <svg
    className={className}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth={2}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M22 11.08V12a10 10 0 11-5.93-9.14" />
    <polyline points="22 4 12 14.01 9 11.01" />
  </svg>
);

const FileTextIcon: React.FC<{ className?: string }> = ({ className }) => (
  <svg
    className={className}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth={1.5}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
    <polyline points="14 2 14 8 20 8" />
    <line x1="16" y1="13" x2="8" y2="13" />
    <line x1="16" y1="17" x2="8" y2="17" />
    <polyline points="10 9 9 9 8 9" />
  </svg>
);

const EyeOffIcon: React.FC<{ className?: string }> = ({ className }) => (
  <svg
    className={className}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth={1.5}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24" />
    <line x1="1" y1="1" x2="23" y2="23" />
  </svg>
);

/* ------------------------------------------------------------------ */
/*  Document‑type icons (coloured)                                     */
/* ------------------------------------------------------------------ */

const AadharIcon: React.FC = () => (
  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#007cf0] to-[#0066ff] flex items-center justify-center shadow-sm">
    <svg
      className="w-6 h-6 text-white"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <circle cx="9" cy="11" r="2" />
      <path d="M15 8h2M15 12h2M7 16h10" />
    </svg>
  </div>
);

const MedRegIcon: React.FC = () => (
  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#00b3ff] to-[#007cf0] flex items-center justify-center shadow-sm">
    <ShieldIcon className="w-6 h-6 text-white" />
  </div>
);

const MedDegreeIcon: React.FC = () => (
  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#007cf0] to-[#6366f1] flex items-center justify-center shadow-sm">
    <svg
      className="w-6 h-6 text-white"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M22 10v6M2 10l10-5 10 5-10 5z" />
      <path d="M6 12v5c0 1.66 2.69 3 6 3s6-1.34 6-3v-5" />
    </svg>
  </div>
);

const ExperienceIcon: React.FC = () => (
  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#6366f1] to-[#a855f7] flex items-center justify-center shadow-sm">
    <svg
      className="w-6 h-6 text-white"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M4.8 2.3A.3.3 0 105 2H4a2 2 0 00-2 2v5a2 2 0 002 2h1a1 1 0 011 1v5a2 2 0 002 2h1.5" />
      <path d="M8 15a6.65 6.65 0 008 0" />
      <path d="M12 12V2" />
      <path d="M19.2 2.3A.3.3 0 0019 2h1a2 2 0 012 2v5a2 2 0 01-2 2h-1a1 1 0 00-1 1v5a2 2 0 01-2 2h-1.5" />
    </svg>
  </div>
);

const DOCUMENT_ICONS: Record<DocumentId, React.FC> = {
  aadhar: AadharIcon,
  medReg: MedRegIcon,
  medDegree: MedDegreeIcon,
  experience: ExperienceIcon,
};

/* ------------------------------------------------------------------ */
/*  DocumentCard sub‑component                                        */
/* ------------------------------------------------------------------ */

const DOC_ID_TO_FIELD: Record<DocumentId, string> = {
  aadhar: "doc_aadhar",
  medReg: "doc_medical_registration",
  medDegree: "doc_medical_degree",
  experience: "doc_experience",
};

interface DocumentCardProps {
  doc: DocumentMeta;
  uploadedFile: UploadedFile | null;
  onFileSelect: (docId: DocumentId, file: File) => void;
  onRemove: (docId: DocumentId) => void;
  onView: (docId: DocumentId) => void;
}

const DocumentCard: React.FC<DocumentCardProps> = ({
  doc,
  uploadedFile,
  onFileSelect,
  onRemove,
  onView,
}) => {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  const IconComponent = DOCUMENT_ICONS[doc.id];

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files[0];
      if (file) onFileSelect(doc.id, file);
    },
    [doc.id, onFileSelect]
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) onFileSelect(doc.id, file);
      if (inputRef.current) inputRef.current.value = "";
    },
    [doc.id, onFileSelect]
  );

  const status = uploadedFile?.status ?? "pending";

  return (
    <div className="rounded-2xl border border-slate-100 bg-white px-5 py-5 sm:px-6 sm:py-7 shadow-card flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 sm:gap-6">
      {/* Top row on mobile / Left on desktop: icon + info + badge */}
      <div className="flex items-center gap-3 sm:gap-4 min-w-0">
        <IconComponent />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 sm:gap-0 flex-wrap">
            <h3 className="text-sm sm:text-base font-medium text-slate-900 truncate">
              {doc.label}
            </h3>
            {/* Badge inline on mobile */}
            <div className="sm:hidden flex-shrink-0">
              {status === "pending" && (
                <span className="inline-flex items-center rounded-full border border-slate-200 px-3 py-0.5 text-[10px] font-medium text-slate-500">
                  Pending
                </span>
              )}
              {status === "selected" && (
                <span className="inline-flex items-center rounded-full border border-slate-300 bg-slate-50 px-3 py-0.5 text-[10px] font-medium text-slate-600">
                  Ready
                </span>
              )}
              {status === "uploading" && (
                <span className="inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-3 py-0.5 text-[10px] font-medium text-blue-600">
                  Uploading...
                </span>
              )}
              {status === "uploaded" && (
                <span className="inline-flex items-center gap-1 rounded-full border border-green-200 bg-green-50 px-3 py-0.5 text-[10px] font-medium text-green-600">
                  <CheckCircleIcon className="w-3 h-3" /> Uploaded
                </span>
              )}
              {status === "error" && (
                <span className="inline-flex items-center rounded-full border border-red-200 bg-red-50 px-3 py-0.5 text-[10px] font-medium text-red-600">
                  Error
                </span>
              )}
            </div>
          </div>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5 sm:mt-1">{doc.description}</p>
        </div>
      </div>

      {/* Centre: status badge (desktop only) */}
      <div className="hidden sm:block flex-shrink-0">
        {status === "pending" && (
          <span className="inline-flex items-center rounded-full border border-slate-200 px-4 py-1 text-xs font-medium text-slate-500">
            Pending
          </span>
        )}
        {status === "selected" && (
          <span className="inline-flex items-center rounded-full border border-slate-300 bg-slate-50 px-4 py-1 text-xs font-medium text-slate-600">
            Ready
          </span>
        )}
        {status === "uploading" && (
          <span className="inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-4 py-1 text-xs font-medium text-blue-600">
            Uploading...
          </span>
        )}
        {status === "uploaded" && (
          <span className="inline-flex items-center gap-1 rounded-full border border-green-200 bg-green-50 px-4 py-1 text-xs font-medium text-green-600">
            <CheckCircleIcon className="w-3.5 h-3.5" /> Uploaded
          </span>
        )}
        {status === "error" && (
          <span className="inline-flex items-center rounded-full border border-red-200 bg-red-50 px-4 py-1 text-xs font-medium text-red-600">
            Error
          </span>
        )}
      </div>

      {/* Bottom on mobile / Right on desktop: drop zone / file preview */}
      <div className="flex-shrink-0 w-full sm:w-auto">
        {(status === "selected" || status === "uploaded") && uploadedFile ? (
          <div className="w-full sm:w-[200px] rounded-xl border border-slate-200 bg-slate-50 p-3 sm:p-4 flex items-center gap-2">
            <FileTextIcon className={`w-5 h-5 flex-shrink-0 ${status === "uploaded" ? "text-green-500" : "text-slate-400"}`} />
            <span className="text-xs text-slate-600 truncate flex-1">
              {uploadedFile.file?.name ?? uploadedFile.fileName ?? "Uploaded file"}
            </span>
            {uploadedFile.url && (
              <button
                type="button"
                onClick={() => onView(doc.id)}
                className="text-slate-400 hover:text-blue-500 flex-shrink-0"
                title="View file"
              >
                <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                  <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6" />
                  <polyline points="15 3 21 3 21 9" />
                  <line x1="10" y1="14" x2="21" y2="3" />
                </svg>
              </button>
            )}
            <button
              type="button"
              onClick={() => onRemove(doc.id)}
              className="text-slate-400 hover:text-red-500 flex-shrink-0"
            >
              <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
        ) : (
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
            className={`w-full sm:w-[200px] rounded-xl border-2 border-dashed p-3 sm:p-4 flex flex-col items-center gap-1.5 transition-colors cursor-pointer ${
              dragOver
                ? "border-blue-400 bg-blue-50"
                : "border-slate-200 bg-slate-50/50"
            }`}
            onClick={() => inputRef.current?.click()}
          >
            <UploadCloudIcon className="w-6 h-6 text-slate-400" />
            <span className="text-[11px] text-slate-400">
              Drag and drop your file here
            </span>
            <span className="text-[11px] text-slate-400">or</span>
            <span className="inline-flex items-center gap-1 rounded-md bg-gradient-to-r from-[#007cf0] to-[#00b3ff] px-4 py-1.5 text-[11px] font-medium text-white">
              <UploadCloudIcon className="w-3.5 h-3.5" /> Browse Files
            </span>
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp"
              onChange={handleFileChange}
              className="hidden"
            />
          </div>
        )}
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------ */
/*  S3 upload helper                                                   */
/* ------------------------------------------------------------------ */

function uploadToS3(url: string, file: File, onProgress: (p: number) => void): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.upload.addEventListener("progress", (e) => {
      if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100));
    });
    xhr.addEventListener("load", () =>
      xhr.status >= 200 && xhr.status < 300
        ? resolve()
        : reject(new Error(`S3 upload failed: ${xhr.status}`))
    );
    xhr.addEventListener("error", () => reject(new Error("Upload network error")));
    xhr.open("PUT", url);
    xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
    xhr.send(file);
  });
}

/* ------------------------------------------------------------------ */
/*  Main page component                                                */
/* ------------------------------------------------------------------ */

const DocumentUploadPage: React.FC = () => {
  const navigate = useNavigate();
  const [files, setFiles] = useState<Record<string, UploadedFile>>({});
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    OnboardingAPI.listDocuments()
      .then((data) => {
        const initial: Record<string, UploadedFile> = {};
        for (const [field, url] of Object.entries(data) as [string, string | null][]) {
          const docId = URL_TO_DOC_ID[field];
          if (docId && url) {
            let s3Key: string | undefined;
            try { s3Key = new URL(url).pathname.slice(1); } catch { /* keep undefined */ }
            initial[docId] = {
              file: null,
              url,
              s3Key,
              fileName: DOCUMENTS.find((d) => d.id === docId)?.label,
              status: "uploaded",
              progress: 100,
            };
          }
        }
        if (Object.keys(initial).length > 0) setFiles(initial);
      })
      .catch(() => { /* no docs yet — start fresh */ });
  }, []);

  /* Derived counts — "selected" counts the same as "uploaded" for readiness */
  const uploadedCount = Object.values(files).filter(
    (f) => f.status === "uploaded" || f.status === "selected"
  ).length;
  const requiredDocs = DOCUMENTS.filter((d) => d.required);
  const missingRequired = requiredDocs.filter(
    (d) => files[d.id]?.status !== "uploaded" && files[d.id]?.status !== "selected"
  ).length;
  const totalRemaining = DOCUMENTS.filter(
    (d) => files[d.id]?.status !== "uploaded" && files[d.id]?.status !== "selected"
  ).length;

  /* Handlers */
  const handleFileSelect = useCallback(
    (docId: DocumentId, file: File) => {
      setError(null);

      if (!ACCEPTED_TYPES.includes(file.type)) {
        setError("Only PDF and image files (PNG, JPG, WEBP) are accepted.");
        return;
      }
      if (file.size > MAX_FILE_SIZE) {
        setError("File size must be under 5 MB.");
        return;
      }

      setFiles((prev) => ({
        ...prev,
        [docId]: { file, status: "selected", progress: 0 },
      }));
    },
    []
  );

  const handleRemove = useCallback((docId: DocumentId) => {
    setFiles((prev) => {
      const copy = { ...prev };
      delete copy[docId];
      return copy;
    });
  }, []);

  const handleView = useCallback(async (docId: DocumentId) => {
    const docField = DOC_ID_TO_FIELD[docId];
    try {
      const { view_url } = await OnboardingAPI.getDocumentViewUrl(docField);
      window.open(view_url, "_blank", "noopener,noreferrer");
    } catch {
      setError("Could not load document for viewing. Please try again.");
    }
  }, []);

  const handleSaveDraft = () => {
    const draft = Object.entries(files).reduce(
      (acc, [id, f]) => ({ ...acc, [id]: f.file?.name ?? f.fileName ?? id }),
      {}
    );
    localStorage.setItem("kaagazy_doc_draft", JSON.stringify(draft));
    alert("Draft saved successfully.");
  };

  const DOC_FIELD_MAP: Record<DocumentId, keyof DocumentPresignedUrlSet> = {
    aadhar: "doc_aadhar",
    medReg: "doc_medical_registration",
    medDegree: "doc_medical_degree",
    experience: "doc_experience",
  };

  const handleSubmit = async () => {
    setError(null);

    if (missingRequired > 0) {
      setError(
        `Please upload all ${requiredDocs.length} required documents before submitting.`
      );
      return;
    }

    setSubmitting(true);
    try {
      const urlSet = await OnboardingAPI.getPresignedUrls();
      const uploadedKeys: Record<string, string> = {};

      if (urlSet.s3_enabled) {
        await Promise.all(
          (Object.entries(files) as [DocumentId, UploadedFile][]).map(async ([docId, f]) => {
            const fieldName = DOC_FIELD_MAP[docId];

            // Already uploaded to S3 — reuse the existing key, no re-upload needed
            if (f.status === "uploaded" && f.s3Key) {
              uploadedKeys[fieldName as string] = f.s3Key;
              return;
            }

            // New file selected — upload to S3
            if (f.status === "selected" && f.file) {
              const entry = urlSet[fieldName] as PresignedUrlEntry;
              if (!entry?.upload_url) return;

              setFiles((prev) => ({
                ...prev,
                [docId]: { ...prev[docId], status: "uploading", progress: 0 },
              }));

              await uploadToS3(entry.upload_url, f.file, (p) =>
                setFiles((prev) => ({
                  ...prev,
                  [docId]: { ...prev[docId], progress: p },
                }))
              );

              setFiles((prev) => ({
                ...prev,
                [docId]: { ...prev[docId], status: "uploaded", progress: 100 },
              }));
              uploadedKeys[fieldName as string] = entry.s3_key;
            }
          })
        );
      }

      await OnboardingAPI.submitDocuments(uploadedKeys);
      navigate("/onboarding/email-verification", { replace: true });
    } catch (err: any) {
      setError(err?.message || "Submission failed. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen flex">
      {/* Bottom gradient bleed across full width */}
      <div
        className="absolute bottom-0 left-0 right-0 h-32 pointer-events-none"
        style={{
          background:
            "linear-gradient(to top, #00dfd8 0%, transparent 100%)",
          opacity: 0.15,
        }}
      />

      {/* ───── Left panel (40%) ───── */}
      <div
        className="hidden md:flex w-[40%] min-h-screen flex-col relative"
        style={{
          background:
            "linear-gradient(180deg, #007cf0 0%, #00b3ff 40%, #00dfd8 100%)",
        }}
      >
        {/* Content */}
        <div className="flex flex-col justify-start pt-12 px-10 lg:px-14 pb-10 text-white">
          {/* Shield icon */}
          <div className="w-[88px] h-[88px] rounded-[22px] bg-white/15 backdrop-blur-md border border-white/25 flex items-center justify-center mb-10 shadow-lg">
            <ShieldIcon className="w-11 h-11 text-white" />
          </div>

          <p className="text-base font-normal text-white/60 mb-3">
            Step 2 of 3
          </p>

          <h1 className="text-[48px] font-bold leading-[1.1] tracking-tight">
            Verify Your
            <br />
            Credentials
          </h1>

          <p className="text-[17px] text-white/70 mt-6 leading-relaxed max-w-[360px]">
            Upload your official documents to verify your medical credentials.
            This ensures the security and authenticity of our healthcare
            platform.
          </p>

          {/* Upload progress */}
          <div className="mt-10 rounded-2xl bg-white/10 backdrop-blur-md border border-white/15 p-5 max-w-[360px]">
            <div className="flex items-center justify-between mb-3">
              <span className="text-[15px] font-medium text-white/90">
                Upload Progress
              </span>
              <span className="text-[15px] font-semibold text-white">
                {uploadedCount}/{DOCUMENTS.length}
              </span>
            </div>
            <div className="h-2 w-full rounded-full bg-white/20 overflow-hidden">
              <div
                className="h-full rounded-full bg-white transition-all duration-500"
                style={{
                  width: `${(uploadedCount / DOCUMENTS.length) * 100}%`,
                }}
              />
            </div>
            <p className="text-sm text-white/50 mt-3">
              {totalRemaining > 0
                ? `${totalRemaining} document${totalRemaining > 1 ? "s" : ""} remaining`
                : "All documents uploaded"}
            </p>
          </div>
        </div>
      </div>

      {/* ───── Right panel (60%) ───── */}
      <div className="flex flex-col w-full md:w-[60%] bg-white overflow-y-auto relative z-10">
        <div className="flex-1 px-4 sm:px-6 md:px-12 py-6 sm:py-10 md:py-12 max-w-[780px]">
          {/* Mobile-only step indicator */}
          <div className="md:hidden mb-4">
            <p className="text-xs font-medium text-slate-400">Step 2 of 3</p>
          </div>

          {/* Header */}
          <h2 className="text-xl sm:text-2xl font-semibold text-slate-900 mb-1">
            Upload Documents
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 mb-6 sm:mb-8">
            Please upload clear, legible copies of your documents
          </p>

          {/* Error alert */}
          {error && (
            <div className="mb-4 rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-[11px] text-red-600">
              {error}
            </div>
          )}

          {/* Document cards */}
          <div className="space-y-4">
            {DOCUMENTS.map((doc) => (
              <DocumentCard
                key={doc.id}
                doc={doc}
                uploadedFile={files[doc.id] ?? null}
                onFileSelect={handleFileSelect}
                onRemove={handleRemove}
                onView={handleView}
              />
            ))}
          </div>

          {/* Security notice */}
          <div className="mt-6 rounded-2xl border border-blue-100 bg-blue-50/30 p-4 sm:p-6 flex items-start gap-3 sm:gap-4">
            <div className="w-10 h-10 sm:w-12 sm:h-12 rounded-xl bg-blue-50 flex items-center justify-center flex-shrink-0">
              <ShieldIcon className="w-5 h-5 sm:w-6 sm:h-6 text-[#007cf0]" />
            </div>
            <div>
              <h4 className="text-sm sm:text-base font-semibold text-slate-900 mb-1 sm:mb-1.5">
                Your Documents are Secure
              </h4>
              <p className="text-xs sm:text-sm text-slate-500 leading-relaxed">
                All uploaded documents are encrypted end-to-end and stored
                securely. We comply with HIPAA regulations and never share your
                personal information without consent. Your data is protected with
                bank-level security.
              </p>
            </div>
          </div>

          {/* Action buttons */}
          <div className="mt-6 sm:mt-8 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 sm:gap-0">
            <button
              type="button"
              onClick={handleSaveDraft}
              className="rounded-full border border-slate-300 bg-white px-6 py-2.5 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50 transition-colors order-2 sm:order-1"
            >
              Save as Draft
            </button>

            <div className="flex items-center justify-between sm:justify-end gap-4 sm:gap-6 order-1 sm:order-2">
              <button
                type="button"
                onClick={() => navigate("/onboarding/clinic-details")}
                className="text-sm font-medium text-slate-500 hover:text-slate-700 transition-colors"
              >
                Back
              </button>

              <button
                type="button"
                onClick={handleSubmit}
                disabled={submitting}
                className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#6366f1] to-[#007cf0] px-5 sm:px-7 py-2.5 text-sm font-medium text-white shadow-sm hover:opacity-90 transition-opacity disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {submitting ? "Submitting..." : "Submit for Verification"}
                {!submitting && <CheckCircleIcon className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Tips */}
          <div className="mt-6 sm:mt-8 grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-4 pt-4 sm:pt-6">
            <div className="flex items-center gap-3 rounded-2xl border border-slate-100 bg-white px-4 py-3 sm:py-4 shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center flex-shrink-0">
                <FileTextIcon className="w-5 h-5 text-[#007cf0]" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-700">
                  Clear Quality
                </p>
                <p className="text-xs text-slate-400 mt-0.5">
                  Ensure text is readable
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3 rounded-2xl border border-slate-100 bg-white px-4 py-3 sm:py-4 shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-pink-50 flex items-center justify-center flex-shrink-0">
                <EyeOffIcon className="w-5 h-5 text-pink-500" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-700">
                  No Glare
                </p>
                <p className="text-xs text-slate-400 mt-0.5">
                  Avoid reflections
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3 rounded-2xl border border-slate-100 bg-white px-4 py-3 sm:py-4 shadow-sm">
              <div className="w-10 h-10 rounded-xl bg-green-50 flex items-center justify-center flex-shrink-0">
                <CheckCircleIcon className="w-5 h-5 text-green-500" />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-700">
                  Valid Documents
                </p>
                <p className="text-xs text-slate-400 mt-0.5">
                  Current & not expired
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DocumentUploadPage;
