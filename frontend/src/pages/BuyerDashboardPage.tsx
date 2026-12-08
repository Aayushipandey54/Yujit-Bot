import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CheckCircle2, Clock, MessageSquare, TrendingDown } from 'lucide-react';
import { api, formatINR } from '../services/api';
import type { BuyerAnalytics } from '../types';

export function BuyerDashboardPage() {
  const [data, setData] = useState<BuyerAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<BuyerAnalytics>('/analytics/buyer')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="mx-auto max-w-7xl p-8 text-sm text-slate-500">Loading buyer analytics...</div>;
  }

  if (!data) return null;

  const stats = [
    { label: 'Total Negotiations', value: data.total_negotiations, icon: MessageSquare, color: 'text-navy-900' },
    { label: 'Ongoing Rooms', value: data.ongoing_negotiations, icon: Clock, color: 'text-ai-600' },
    { label: 'Successful Deals', value: data.successful_deals, icon: CheckCircle2, color: 'text-emerald-600' },
    { label: 'Total Savings', value: formatINR(data.total_savings), icon: TrendingDown, color: 'text-emerald-700' },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Buyer Dashboard</h1>
          <p className="mt-1 text-sm text-slate-600">
            Real-time savings intelligence computed from your completed negotiations.
          </p>
        </div>
        <Link
          to="/marketplace"
          className="rounded-xl bg-ai-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-ai-700"
        >
          Browse Marketplace
        </Link>
      </div>

      {/* KPI Cards */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">{s.label}</span>
              <s.icon className={`h-5 w-5 ${s.color}`} />
            </div>
            <p className="mt-3 text-2xl font-extrabold text-navy-900">{s.value}</p>
          </div>
        ))}
      </div>

      {/* Chart + Summary */}
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <h2 className="text-base font-bold text-navy-900">Deal Volume &amp; Savings Over Time</h2>
          {data.monthly_metrics.length === 0 ? (
            <div className="flex h-64 items-center justify-center text-sm text-slate-500">
              Complete a negotiation to visualize your savings chart.
            </div>
          ) : (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.monthly_metrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="total_volume" name="Deal Spend (₹)" fill="#0F172A" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="total_savings_or_discount" name="Savings (₹)" fill="#10B981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-navy-900">Efficiency Metrics</h2>
          <div className="mt-4 space-y-4 text-sm">
            <div className="flex justify-between border-b border-slate-100 pb-3">
              <span className="text-slate-600">Avg. Savings / Deal</span>
              <span className="font-bold text-emerald-700">{formatINR(data.average_savings)}</span>
            </div>
            <div className="flex justify-between border-b border-slate-100 pb-3">
              <span className="text-slate-600">Avg. Discount Received</span>
              <span className="font-bold text-ai-700">{data.average_discount_pct}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-600">Avg. Rounds to Close</span>
              <span className="font-bold text-navy-900">{data.average_rounds}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Deals */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-navy-900">Completed Deals</h2>
        {data.recent_deals.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No completed deals yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-2.5">Product</th>
                  <th className="py-2.5">Listed</th>
                  <th className="py-2.5">Final Price</th>
                  <th className="py-2.5">Savings</th>
                  <th className="py-2.5">Rounds</th>
                  <th className="py-2.5">Room</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_deals.map((d) => (
                  <tr key={d.id}>
                    <td className="py-3 font-semibold text-navy-900">{d.product_name || `Product #${d.product_id}`}</td>
                    <td className="py-3 text-slate-600">{formatINR(d.listed_price)}</td>
                    <td className="py-3 font-bold text-navy-900">{formatINR(d.final_price)}</td>
                    <td className="py-3 font-semibold text-emerald-700">
                      {formatINR(d.buyer_savings)} ({d.discount_pct}%)
                    </td>
                    <td className="py-3 text-slate-600">{d.rounds_count}</td>
                    <td className="py-3">
                      <Link to={`/negotiations/${d.negotiation_id}`} className="font-semibold text-ai-600 hover:underline">
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
