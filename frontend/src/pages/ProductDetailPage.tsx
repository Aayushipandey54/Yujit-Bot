import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Bot, Building2, Package, ShieldCheck, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, formatINR } from '../services/api';
import type { Product } from '../types';

export function ProductDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [product, setProduct] = useState<Product | null>(null);
  const [loading, setLoading] = useState(true);
  const [budget, setBudget] = useState('');
  const [quantity, setQuantity] = useState(1);
  const [initialMessage, setInitialMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get<Product>(`/products/${id}`)
      .then((res) => {
        setProduct(res.data);
        setInitialMessage(
          `I like ${res.data.name}, but my budget is ₹${Math.round(res.data.listed_price * 0.85).toLocaleString('en-IN')}. Can you offer a better price?`
        );
      })
      .catch(() => setError('Product not found'))
      .finally(() => setLoading(false));
  }, [id]);

  const handleStartNegotiation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      navigate('/login');
      return;
    }
    if (!product) return;
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/negotiations', {
        product_id: product.id,
        buyer_target_budget: budget ? Number(budget) : undefined,
        quantity,
        initial_message: initialMessage.trim() || undefined,
      });
      navigate(`/negotiations/${res.data.id}`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not start negotiation');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="mx-auto max-w-6xl p-8 text-sm text-slate-500">Loading product...</div>;
  }

  if (!product) {
    return (
      <div className="mx-auto max-w-6xl p-8">
        <p className="text-red-600">{error || 'Product not found'}</p>
        <Link to="/marketplace" className="mt-4 inline-block text-sm font-semibold text-ai-600">
          Back to Marketplace
        </Link>
      </div>
    );
  }

  const isOwnProduct = user?.id === product.seller_id;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <Link to="/marketplace" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-navy-900">
        <ArrowLeft className="h-4 w-4" />
        Back to Marketplace
      </Link>

      <div className="mt-6 grid gap-8 lg:grid-cols-2">
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
          {product.images?.[0] ? (
            <img src={product.images[0]} alt={product.name} className="h-96 w-full object-cover" />
          ) : (
            <div className="flex h-96 items-center justify-center bg-slate-100 text-slate-400">
              <Package className="h-16 w-16" />
            </div>
          )}
        </div>

        <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div>
            <div className="flex items-center justify-between">
              <span className="rounded-full bg-ai-50 px-3 py-1 text-xs font-semibold text-ai-700">
                {product.category}
              </span>
              <span className="text-xs font-medium text-slate-500">{product.stock} units available</span>
            </div>

            <h1 className="mt-3 text-2xl font-bold text-navy-900">{product.name}</h1>
            <div className="mt-2 flex items-center gap-2 text-sm text-slate-600">
              <Building2 className="h-4 w-4 text-slate-400" />
              <span>Sold by {product.seller?.company_name || product.seller?.full_name || 'Verified Seller'}</span>
            </div>

            <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Listed Price</p>
              <p className="mt-1 text-3xl font-extrabold text-navy-900">{formatINR(product.listed_price)}</p>
              {product.min_acceptable_price !== undefined && (
                <p className="mt-1 text-xs font-medium text-ai-700">
                  Private Seller Floor (visible only to you): {formatINR(product.min_acceptable_price)}
                </p>
              )}
            </div>

            <p className="mt-4 text-sm leading-relaxed text-slate-600">{product.description}</p>
          </div>

          <div className="mt-6 border-t border-slate-200 pt-5">
            {isOwnProduct ? (
              <Link
                to="/seller/products"
                className="block w-full rounded-xl bg-navy-900 py-3 text-center text-sm font-semibold text-white hover:bg-navy-800"
              >
                Manage This Listing
              </Link>
            ) : !product.negotiation_enabled ? (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
                Negotiation is disabled by the seller for this item.
              </div>
            ) : (
              <form onSubmit={handleStartNegotiation} className="space-y-3">
                <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
                  <Sparkles className="h-4 w-4 text-ai-600" />
                  Start AI-Assisted Negotiation
                </div>

                {error && (
                  <div className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</div>
                )}

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-600">Target Budget (₹)</label>
                    <input
                      type="number"
                      min={1}
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      placeholder="e.g. 48000"
                      className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-ai-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">Quantity</label>
                    <input
                      type="number"
                      min={1}
                      max={product.stock}
                      value={quantity}
                      onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}
                      className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-ai-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-600">Opening Message</label>
                  <textarea
                    rows={2}
                    value={initialMessage}
                    onChange={(e) => setInitialMessage(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-ai-500 focus:outline-none"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting || product.stock < 1}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-ai-600 py-3 text-sm font-semibold text-white shadow-sm hover:bg-ai-700 disabled:opacity-60"
                >
                  <Bot className="h-4 w-4" />
                  {submitting ? 'Opening Negotiation Room...' : 'Enter Negotiation Room'}
                </button>
                <p className="flex items-center justify-center gap-1.5 text-[11px] text-slate-500">
                  <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                  AI recommends fair offers; deals finalize only after explicit acceptance.
                </p>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
