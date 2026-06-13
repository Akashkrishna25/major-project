import React, { useEffect, useState } from "react";
import { Download, Eye, FileText, Bot, Cpu } from "lucide-react";
import toast from "react-hot-toast";
import { getApplications, getReport, downloadReport } from "../services/api";
import StatusBadge from "../components/ui/StatusBadge";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import { formatDate, formatCurrency } from "../utils/formatters";

export default function ReportsPage() {
  const [apps, setApps]       = useState([]);
  const [reports, setReports] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getApplications()
      .then(async (r) => {
        const verifiedApps = r.data.filter((a) => a.status !== "pending");
        setApps(verifiedApps);
        const reportMap = {};
        await Promise.all(
          verifiedApps.map((a) =>
            getReport(a.id)
              .then((rr) => { reportMap[a.id] = rr.data; })
              .catch(() => {})
          )
        );
        setReports(reportMap);
      })
      .catch(() => toast.error("Failed to load reports"))
      .finally(() => setLoading(false));
  }, []);

  const handleDownload = (appId) => {
    window.open(downloadReport(appId), "_blank");
  };

  if (loading) return <LoadingSpinner size="lg" />;

  return (
    <div className="space-y-4">
      {apps.length === 0 ? (
        <div className="card text-center py-16">
          <FileText className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500">No verified applications yet.</p>
          <p className="text-sm text-slate-400 mt-1">Run verification to generate reports.</p>
        </div>
      ) : apps.map((app) => {
        const report = reports[app.id];
        return (
          <div key={app.id} className="card flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-2">
                <p className="font-semibold">#{app.id} – {app.applicant_name || "Unnamed"}</p>
                <StatusBadge status={app.status} />
                {report?.verification_mode && (
                  <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${
                    report.verification_mode === "agentic" ? "bg-purple-100 text-purple-700" : "bg-slate-100 text-slate-600"
                  }`}>
                    {report.verification_mode === "agentic" ? <Bot className="w-3 h-3" /> : <Cpu className="w-3 h-3" />}
                    {report.verification_mode === "agentic" ? "Multi-Agent" : "Rule-Based"}
                  </span>
                )}
                {report?.fraud_flag && (
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-red-100 text-red-700 font-medium">
                    ⚠ Fraud Flag
                  </span>
                )}
              </div>
              <div className="flex flex-wrap gap-4 text-sm text-slate-500">
                <span>Loan: {formatCurrency(app.loan_amount)}</span>
                <span>Created: {formatDate(app.created_at)}</span>
                {report && (
                  <>
                    <span className={report.verification_score >= 60 ? "text-green-600" : "text-red-600"}>
                      Verification: {report.verification_score}/100
                    </span>
                    <span className={report.risk_score < 40 ? "text-green-600" : "text-red-600"}>
                      Risk: {report.risk_score}/100
                    </span>
                  </>
                )}
              </div>
              {report?.agent_summary && (
                <p className="text-sm text-slate-600 mt-2 italic">"{report.agent_summary}"</p>
              )}
            </div>
            {report?.pdf_path && (
              <button onClick={() => handleDownload(app.id)}
                className="btn-primary flex items-center gap-2 whitespace-nowrap">
                <Download className="w-4 h-4" /> Download PDF
              </button>
            )}
          </div>
        );
      })}
    </div>
  );
}
