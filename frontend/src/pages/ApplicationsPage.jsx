import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plus, Trash2, Eye, RefreshCw } from "lucide-react";
import toast from "react-hot-toast";
import { getApplications, createApplication, deleteApplication } from "../services/api";
import StatusBadge from "../components/ui/StatusBadge";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import { formatCurrency, formatDate } from "../utils/formatters";

export default function ApplicationsPage() {
  const [apps, setApps]         = useState([]);
  const [loading, setLoading]   = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm]           = useState({ applicant_name: "", loan_amount: "" });
  const navigate = useNavigate();

  const load = () => {
    setLoading(true);
    getApplications()
      .then((r) => setApps(r.data))
      .catch(() => toast.error("Failed to load applications"))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      const { data } = await createApplication({
        applicant_name: form.applicant_name,
        loan_amount: parseFloat(form.loan_amount),
      });
      toast.success("Application created!");
      setShowModal(false);
      setForm({ applicant_name: "", loan_amount: "" });
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Creation failed");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this application?")) return;
    try {
      await deleteApplication(id);
      toast.success("Deleted");
      setApps((prev) => prev.filter((a) => a.id !== id));
    } catch {
      toast.error("Delete failed");
    }
  };

  return (
    <div className="space-y-6">
      {/* Top bar */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-500">{apps.length} application(s)</p>
        <div className="flex gap-2">
          <button onClick={load} className="btn-secondary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
          <button onClick={() => setShowModal(true)} className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> New Application
          </button>
        </div>
      </div>

      {/* Table */}
      {loading ? <LoadingSpinner /> : (
        <div className="card p-0 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                {["ID", "Applicant", "Loan Amount", "Status", "Created", "Actions"].map((h) => (
                  <th key={h} className="text-left px-5 py-3 font-semibold text-slate-600 text-xs uppercase tracking-wide">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {apps.length === 0 ? (
                <tr><td colSpan={6} className="text-center py-12 text-slate-400">No applications yet</td></tr>
              ) : apps.map((app) => (
                <tr key={app.id} className="border-b border-slate-100 hover:bg-slate-50 transition-colors">
                  <td className="px-5 py-3 font-mono text-slate-500">#{app.id}</td>
                  <td className="px-5 py-3 font-medium">{app.applicant_name || "—"}</td>
                  <td className="px-5 py-3">{formatCurrency(app.loan_amount)}</td>
                  <td className="px-5 py-3"><StatusBadge status={app.status} /></td>
                  <td className="px-5 py-3 text-slate-500">{formatDate(app.created_at)}</td>
                  <td className="px-5 py-3">
                    <div className="flex gap-2">
                      <button onClick={() => navigate(`/upload?app=${app.id}`)}
                        className="p-1.5 rounded-lg text-blue-600 hover:bg-blue-50" title="Upload docs">
                        <Eye className="w-4 h-4" />
                      </button>
                      <button onClick={() => handleDelete(app.id)}
                        className="p-1.5 rounded-lg text-red-500 hover:bg-red-50" title="Delete">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Create Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-6">
            <h2 className="text-lg font-semibold mb-4">New Loan Application</h2>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Applicant Name</label>
                <input required value={form.applicant_name}
                  onChange={(e) => setForm({ ...form, applicant_name: e.target.value })}
                  placeholder="Full name" className="input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Loan Amount (₹)</label>
                <input type="number" required min="1000" value={form.loan_amount}
                  onChange={(e) => setForm({ ...form, loan_amount: e.target.value })}
                  placeholder="500000" className="input" />
              </div>
              <div className="flex gap-3 pt-2">
                <button type="button" onClick={() => setShowModal(false)} className="btn-secondary flex-1">
                  Cancel
                </button>
                <button type="submit" className="btn-primary flex-1">Create</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
