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
import { CheckCircle2, IndianRupee, MessageSquare, Package } from 'lucide-react';
import { api, formatINR } from '../services/api';
import type { SellerAnalytics } from '../types';

export function SellerDashboardPage() {
  const [data, setData] = useState<SellerAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<SellerAnalytics>('/analytics/seller')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="mx-auto max-w-7xl p-8 text-sm text-slate-500">Loading seller analytics...</div>;
  }

  if (!data) return null;

  const stats = [
    { label: 'Products Listed', value: data.total_products_listed, icon: Package, color: 'text-navy-900' },
    { label: 'Incoming Negotiations', value: data.incoming_negotiations, icon: MessageSquare, color: 'text-ai-600' },
    { label: 'Successful Deals', value: data.successful_deals, icon: CheckCircle2, color: 'text-emerald-600' },
    { label: 'Total Revenue', value: formatINR(data.total_revenue), icon: IndianRupee, color: 'text-emerald-700' },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Seller Dashboard</h1>
          <p className="mt-1 text-sm text-slate-600">
            Sales conversion, revenue, and discount performance from live database records.
          </p>
        </div>
        <Link
          to="/seller/products"
          className="rounded-xl bg-ai-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-ai-700"
        >
          Manage Products
        </Link>
      </div>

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

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <h2 className="text-base font-bold text-navy-900">Revenue &amp; Discounts Offered</h2>
          {data.monthly_metrics.length === 0 ? (
            <div className="flex h-64 items-center justify-center text-sm text-slate-500">
              No closed deals yet to plot revenue.
            </div>
          ) : (
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.monthly_metrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="total_volume" name="Revenue (₹)" fill="#7C3AED" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="total_savings_or_discount" name="Discount Given (₹)" fill="#94A3B8" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-navy-900">Performance Ratios</h2>
          <div className="mt-4 space-y-4 text-sm">
            <div className="flex justify-between border-b border-slate-100 pb-3">
              <span className="text-slate-600">Deal Conversion Rate</span>
              <span className="font-bold text-emerald-700">{data.deal_conversion_rate}%</span>
            </div>
            <div className="flex justify-between border-b border-slate-100 pb-3">
              <span className="text-slate-600">Avg. Selling Price</span>
              <span className="font-bold text-navy-900">{formatINR(data.average_selling_price)}</span>
            </div>
            <div className="flex justify-between border-b border-slate-100 pb-3">
              <span className="text-slate-600">Avg. Discount Offered</span>
              <span className="font-bold text-ai-700">{formatINR(data.average_discount_offered)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-600">Ongoing Negotiations</span>
              <span className="font-bold text-navy-900">{data.ongoing_negotiations}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-navy-900">Recent Closed Deals</h2>
        {data.recent_deals.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No closed deals yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-2.5">Product</th>
                  <th className="py-2.5">Listed</th>
                  <th className="py-2.5">Agreed Price</th>
                  <th className="py-2.5">Discount</th>
                  <th className="py-2.5">Room</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_deals.map((d) => (
                  <tr key={d.id}>
                    <td className="py-3 font-semibold text-navy-900">{d.product_name || `Product #${d.product_id}`}</td>
                    <td className="py-3 text-slate-600">{formatINR(d.listed_price)}</td>
                    <td className="py-3 font-bold text-emerald-700">{formatINR(d.final_price)}</td>
                    <td className="py-3 text-slate-600">
                      {formatINR(d.seller_discount)} ({d.discount_pct}%)
                    </td>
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
