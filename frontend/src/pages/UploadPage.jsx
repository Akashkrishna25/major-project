import React, { useState, useCallback, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { useDropzone } from "react-dropzone";
import { Upload, FileCheck, AlertCircle, Loader } from "lucide-react";
import toast from "react-hot-toast";
import { uploadDocument, processDocument, getDocuments, getApplications } from "../services/api";

const DOC_TYPES = [
  { value: "aadhaar",          label: "Aadhaar Card" },
  { value: "pan",              label: "PAN Card" },
  { value: "salary_slip",      label: "Salary Slip" },
  { value: "income_cert",      label: "Income Certificate" },
  { value: "employment_cert",  label: "Employment Certificate" },
  { value: "bank_statement",   label: "Bank Statement" },
  { value: "loan_application", label: "Loan Application Form" },
];

export default function UploadPage() {
  const [searchParams]          = useSearchParams();
  const [applicationId, setAppId] = useState(searchParams.get("app") || "");
  const [docType, setDocType]   = useState("aadhaar");
  const [file, setFile]         = useState(null);
  const [uploading, setUploading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [docs, setDocs]         = useState([]);
  const [apps, setApps]         = useState([]);

  useEffect(() => {
    getApplications().then((r) => setApps(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (applicationId) {
      getDocuments(applicationId).then((r) => setDocs(r.data)).catch(() => {});
    }
  }, [applicationId]);

  const onDrop = useCallback((accepted) => {
    if (accepted.length > 0) setFile(accepted[0]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "image/*": [".jpg", ".jpeg", ".png"], "application/pdf": [".pdf"] },
    maxFiles: 1,
    maxSize: 20 * 1024 * 1024,
  });

  const handleUpload = async () => {
    if (!file || !applicationId) return toast.error("Select an application and file first");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("application_id", applicationId);
      fd.append("document_type", docType);
      fd.append("file", file);
      const { data: doc } = await uploadDocument(fd);
      toast.success("Uploaded! Running OCR…");
      setFile(null);

      // Auto-process
      setProcessing(true);
      await processDocument(doc.id);
      toast.success("OCR complete!");
      getDocuments(applicationId).then((r) => setDocs(r.data));
    } catch (err) {
      toast.error(err.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
      setProcessing(false);
    }
  };

  const processedCount = docs.filter((d) => d.processed === 2).length;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* App selector */}
      <div className="card">
        <h2 className="font-semibold text-slate-700 mb-4">Select Application</h2>
        <select value={applicationId} onChange={(e) => setAppId(e.target.value)} className="input">
          <option value="">— Choose application —</option>
          {apps.map((a) => (
            <option key={a.id} value={a.id}>
              #{a.id} – {a.applicant_name || "Unnamed"} (₹{Number(a.loan_amount).toLocaleString()})
            </option>
          ))}
        </select>
      </div>

      {applicationId && (
        <>
          {/* Upload form */}
          <div className="card space-y-4">
            <h2 className="font-semibold text-slate-700">Upload Document</h2>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Document Type</label>
              <select value={docType} onChange={(e) => setDocType(e.target.value)} className="input">
                {DOC_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>

            {/* Dropzone */}
            <div {...getRootProps()} className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
              isDragActive ? "border-primary-500 bg-blue-50" : "border-slate-300 hover:border-primary-400"
            }`}>
              <input {...getInputProps()} />
              <Upload className="w-10 h-10 text-slate-400 mx-auto mb-3" />
              {file ? (
                <p className="text-sm font-medium text-primary-600">{file.name}</p>
              ) : (
                <>
                  <p className="text-sm font-medium text-slate-600">
                    {isDragActive ? "Drop it here!" : "Drag & drop or click to browse"}
                  </p>
                  <p className="text-xs text-slate-400 mt-1">PDF, JPG, PNG — up to 20 MB</p>
                </>
              )}
            </div>

            <button
              onClick={handleUpload}
              disabled={!file || uploading || processing}
              className="btn-primary w-full flex items-center justify-center gap-2">
              {(uploading || processing) && <Loader className="w-4 h-4 animate-spin" />}
              {uploading ? "Uploading…" : processing ? "Running OCR…" : "Upload & Process"}
            </button>
          </div>

          {/* Document list */}
          {docs.length > 0 && (
            <div className="card">
              <h2 className="font-semibold text-slate-700 mb-3">
                Uploaded Documents ({processedCount}/{docs.length} OCR complete)
              </h2>
              <div className="space-y-2">
                {docs.map((doc) => (
                  <div key={doc.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                    <div className="flex items-center gap-3">
                      {doc.processed === 2 ? (
                        <FileCheck className="w-5 h-5 text-green-500" />
                      ) : (
                        <AlertCircle className="w-5 h-5 text-yellow-500" />
                      )}
                      <div>
                        <p className="text-sm font-medium">{doc.original_name || doc.document_type}</p>
                        <p className="text-xs text-slate-400 capitalize">{doc.document_type.replace("_", " ")}</p>
                      </div>
                    </div>
                    <span className={`text-xs px-2 py-1 rounded-full ${
                      doc.processed === 2 ? "bg-green-100 text-green-700" : "bg-yellow-100 text-yellow-700"
                    }`}>
                      {doc.processed === 2 ? "OCR Done" : doc.processed === 1 ? "Preprocessed" : "Raw"}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
