import React, { useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AlertCircle, Sliders } from 'lucide-react';
import { api, formatINR } from '../services/api';
import type { StrategySimulationOutcome } from '../types';

export function StrategySimulatorPage() {
  const [listedPrice, setListedPrice] = useState(55000);
  const [minPrice, setMinPrice] = useState(48500);
  const [buyerOffer, setBuyerOffer] = useState(46000);
  const [rounds, setRounds] = useState(1);
  const [results, setResults] = useState<StrategySimulationOutcome[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.post<StrategySimulationOutcome[]>('/negotiations/simulate-strategy', {
        listed_price: Number(listedPrice),
        min_acceptable_price: Number(minPrice),
        buyer_offer: Number(buyerOffer),
        rounds_completed: Number(rounds),
        quantity: 1,
      });
      setResults(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Simulation failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex items-center gap-2 text-ai-600">
        <Sliders className="h-5 w-5" />
        <span className="text-xs font-bold uppercase tracking-wider">Deterministic Strategy Explorer</span>
      </div>
      <h1 className="mt-1 text-2xl font-bold text-navy-900">Negotiation Strategy Simulator</h1>
      <p className="mt-1 text-sm text-slate-600">
        Compare how Aggressive, Balanced, and Cooperative rules adjust counter-offers for the same scenario.
      </p>

      <div className="mt-4 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800">
        <AlertCircle className="h-4 w-4 shrink-0" />
        Outcomes below are deterministic rule-based simulations for scenario exploration, not guaranteed market predictions.
      </div>

      <form onSubmit={handleSimulate} className="mt-6 grid gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:grid-cols-5">
        <div>
          <label className="block text-xs font-semibold text-slate-600">Listed Price (₹)</label>
          <input
            type="number"
            min={1}
            value={listedPrice}
            onChange={(e) => setListedPrice(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600">Min Acceptable (₹)</label>
          <input
            type="number"
            min={1}
            value={minPrice}
            onChange={(e) => setMinPrice(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600">Buyer Offer (₹)</label>
          <input
            type="number"
            min={1}
            value={buyerOffer}
            onChange={(e) => setBuyerOffer(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-600">Rounds Completed</label>
          <input
            type="number"
            min={0}
            max={8}
            value={rounds}
            onChange={(e) => setRounds(Number(e.target.value))}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
        </div>
        <div className="flex items-end">
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-ai-600 py-2 text-sm font-semibold text-white hover:bg-ai-700"
          >
            {loading ? 'Simulating...' : 'Compare Strategies'}
          </button>
        </div>
      </form>

      {error && <div className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      {results.length > 0 && (
        <div className="mt-6 grid gap-6 lg:grid-cols-3">
          {results.map((r) => (
            <div key={r.strategy} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="rounded-full bg-ai-50 px-3 py-1 text-xs font-bold uppercase text-ai-700">
                  {r.strategy}
                </span>
                <span className="text-xs font-semibold text-slate-500">Simulated</span>
              </div>
              <p className="mt-4 text-2xl font-extrabold text-navy-900">{formatINR(r.recommended_price)}</p>
              <p className="mt-1 text-xs font-semibold text-emerald-700">
                Action: {r.action} · Concession: {r.concession_pct}%
              </p>
              <p className="mt-3 text-sm text-slate-600">{r.rationale}</p>
            </div>
          ))}

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-3">
            <h2 className="text-base font-bold text-navy-900">Recommended Counter-Offer Comparison</h2>
            <div className="mt-4 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={results}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="strategy" />
                  <YAxis domain={['auto', 'auto']} />
                  <Tooltip />
                  <Bar dataKey="recommended_price" name="Simulated Offer (₹)" fill="#7C3AED" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
