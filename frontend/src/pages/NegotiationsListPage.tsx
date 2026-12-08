import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, MessageSquare } from 'lucide-react';
import { api, formatINR } from '../services/api';
import type { Negotiation } from '../types';

export function NegotiationsListPage() {
  const [negotiations, setNegotiations] = useState<Negotiation[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<'all' | 'active' | 'accepted' | 'rejected'>('all');

  useEffect(() => {
    setLoading(true);
    const url = filter === 'all' ? '/negotiations' : `/negotiations?status=${filter}`;
    api
      .get<Negotiation[]>(url)
      .then((res) => setNegotiations(res.data))
      .finally(() => setLoading(false));
  }, [filter]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Negotiations</h1>
          <p className="mt-1 text-sm text-slate-600">Track active rooms, pending offers, and finalized deals.</p>
        </div>
        <div className="flex gap-2">
          {(['all', 'active', 'accepted', 'rejected'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setFilter(tab)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold capitalize ${
                filter === tab
                  ? 'bg-ai-600 text-white'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="mt-8 text-sm text-slate-500">Loading negotiations...</div>
      ) : negotiations.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <MessageSquare className="mx-auto h-10 w-10 text-slate-400" />
          <h3 className="mt-3 text-base font-semibold text-navy-900">No negotiations found</h3>
          <p className="mt-1 text-sm text-slate-500">Browse the marketplace to start an AI-assisted negotiation.</p>
          <Link
            to="/marketplace"
            className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-ai-600 px-4 py-2 text-sm font-semibold text-white"
          >
            Browse Marketplace
          </Link>
        </div>
      ) : (
        <div className="mt-6 space-y-3">
          {negotiations.map((n) => (
            <Link
              key={n.id}
              to={`/negotiations/${n.id}`}
              className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-ai-300"
            >
              <div>
                <div className="flex items-center gap-2.5">
                  <h3 className="text-base font-bold text-navy-900">{n.product?.name || `Room #${n.id}`}</h3>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                      n.status === 'accepted'
                        ? 'bg-emerald-50 text-emerald-700'
                        : n.status === 'active'
                        ? 'bg-ai-50 text-ai-700'
                        : 'bg-red-50 text-red-700'
                    }`}
                  >
                    {n.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  Buyer: {n.buyer_name} · Seller: {n.seller_name} · Rounds: {n.round_count}
                </p>
              </div>
              <div className="flex items-center gap-6">
                <div className="text-right">
                  <p className="text-[11px] uppercase text-slate-400">Current Offer</p>
                  <p className="text-base font-extrabold text-navy-900">{formatINR(n.current_offer_price)}</p>
                </div>
                <ArrowRight className="h-5 w-5 text-slate-400" />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
