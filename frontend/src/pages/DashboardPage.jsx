import React, { useEffect, useState } from "react";
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis,
  Tooltip, LineChart, Line, CartesianGrid, Legend, ResponsiveContainer
} from "recharts";
import { FileText, CheckCircle, XCircle, Clock, AlertTriangle, TrendingUp } from "lucide-react";
import { getDashboardStats } from "../services/api";
import StatCard from "../components/ui/StatCard";
import LoadingSpinner from "../components/ui/LoadingSpinner";
import toast from "react-hot-toast";

const PIE_COLORS = ["#16a34a", "#dc2626", "#d97706", "#3b82f6"];

export default function DashboardPage() {
  const [stats, setStats]   = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboardStats()
      .then((r) => setStats(r.data))
      .catch(() => toast.error("Failed to load dashboard stats"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner size="lg" />;
  if (!stats)  return <p className="text-red-500">Could not load stats.</p>;

  const pieData = [
    { name: "Approved",      value: stats.approved },
    { name: "Rejected",      value: stats.rejected },
    { name: "Manual Review", value: stats.manual_review },
    { name: "Pending",       value: stats.pending },
  ].filter((d) => d.value > 0);

  return (
    <div className="space-y-6">
      {/* Stat grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <StatCard label="Total Applications" value={stats.total_applications} icon={FileText}  color="blue" />
        <StatCard label="Approved"           value={stats.approved}           icon={CheckCircle} color="green" />
        <StatCard label="Rejected"           value={stats.rejected}           icon={XCircle}    color="red" />
        <StatCard label="Pending"            value={stats.pending}            icon={Clock}       color="yellow" />
        <StatCard label="Manual Review"      value={stats.manual_review}      icon={TrendingUp}  color="purple" />
        <StatCard label="Fraud Alerts"       value={stats.fraud_alerts}       icon={AlertTriangle} color="red"
          sub={`Avg score: ${stats.avg_verification_score}/100`} />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pie */}
        <div className="card">
          <h3 className="text-base font-semibold text-slate-700 mb-4">Application Status Distribution</h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={pieData} cx="50%" cy="50%" outerRadius={90}
                dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                {pieData.map((_, i) => (
                  <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Bar */}
        <div className="card">
          <h3 className="text-base font-semibold text-slate-700 mb-4">Monthly Application Trend</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={stats.monthly_trend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Applications" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Line chart */}
      {stats.monthly_trend.length > 1 && (
        <div className="card">
          <h3 className="text-base font-semibold text-slate-700 mb-4">Applications Over Time</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={stats.monthly_trend}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="month" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="count" stroke="#3b82f6" strokeWidth={2}
                dot={{ r: 4 }} name="Applications" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
