import React, { useEffect, useState } from 'react';
import { Edit2, Plus, Trash2, Upload } from 'lucide-react';
import { api, formatINR } from '../services/api';
import type { Product } from '../types';

export function SellerProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [showForm, setShowForm] = useState(false);

  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('Laptops');
  const [listedPrice, setListedPrice] = useState('');
  const [minPrice, setMinPrice] = useState('');
  const [stock, setStock] = useState('5');
  const [imageUrl, setImageUrl] = useState('');
  const [negotiationEnabled, setNegotiationEnabled] = useState(true);
  const [strategy, setStrategy] = useState<'aggressive' | 'balanced' | 'cooperative'>('balanced');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const loadProducts = async () => {
    setLoading(true);
    try {
      const res = await api.get<Product[]>('/products/seller/mine');
      setProducts(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProducts();
  }, []);

  const resetForm = () => {
    setEditingId(null);
    setName('');
    setDescription('');
    setCategory('Laptops');
    setListedPrice('');
    setMinPrice('');
    setStock('5');
    setImageUrl('');
    setNegotiationEnabled(true);
    setStrategy('balanced');
    setError('');
  };

  const startEdit = (p: Product) => {
    setEditingId(p.id);
    setName(p.name);
    setDescription(p.description);
    setCategory(p.category);
    setListedPrice(String(p.listed_price));
    setMinPrice(String(p.min_acceptable_price || ''));
    setStock(String(p.stock));
    setImageUrl(p.images?.[0] || '');
    setNegotiationEnabled(p.negotiation_enabled);
    setStrategy((p.preferred_strategy as 'aggressive' | 'balanced' | 'cooperative') || 'balanced');
    setShowForm(true);
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await api.post<{ url: string }>('/products/upload-image', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setImageUrl(res.data.url);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Image upload failed');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    const payload = {
      name,
      description,
      category,
      listed_price: Number(listedPrice),
      min_acceptable_price: Number(minPrice),
      stock: Number(stock),
      images: imageUrl.trim() ? [imageUrl.trim()] : [],
      negotiation_enabled: negotiationEnabled,
      preferred_strategy: strategy,
    };

    try {
      if (editingId) {
        await api.put(`/products/${editingId}`, payload);
      } else {
        await api.post('/products', payload);
      }
      resetForm();
      setShowForm(false);
      await loadProducts();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to save product');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm('Delete this product listing?')) return;
    await api.delete(`/products/${id}`);
    await loadProducts();
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Seller Product Management</h1>
          <p className="mt-1 text-sm text-slate-600">
            Configure listed prices, stock, and private minimum acceptable prices.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            resetForm();
            setShowForm(!showForm);
          }}
          className="inline-flex items-center gap-1.5 rounded-xl bg-ai-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-ai-700"
        >
          <Plus className="h-4 w-4" />
          {showForm ? 'Close Form' : 'Add Product'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-navy-900">
            {editingId ? 'Edit Product' : 'List New Product'}
          </h2>
          {error && <div className="mt-3 rounded-xl bg-red-50 px-4 py-2.5 text-sm text-red-700">{error}</div>}

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Product Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Dell XPS 15 Laptop"
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="Laptops">Laptops</option>
                <option value="Audio">Audio</option>
                <option value="Monitors">Monitors</option>
                <option value="Accessories">Accessories</option>
                <option value="Electronics">Electronics</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Listed Price (₹)</label>
              <input
                type="number"
                required
                min={1}
                value={listedPrice}
                onChange={(e) => setListedPrice(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">
                Private Minimum Acceptable Price (₹)
              </label>
              <input
                type="number"
                required
                min={1}
                value={minPrice}
                onChange={(e) => setMinPrice(e.target.value)}
                className="mt-1 w-full rounded-xl border border-ai-200 bg-ai-50/40 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Available Stock</label>
              <input
                type="number"
                required
                min={0}
                value={stock}
                onChange={(e) => setStock(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">AI Negotiation Strategy</label>
              <select
                value={strategy}
                onChange={(e) => setStrategy(e.target.value as 'aggressive' | 'balanced' | 'cooperative')}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="aggressive">Aggressive (Preserve Margin)</option>
                <option value="balanced">Balanced (Fair Convergence)</option>
                <option value="cooperative">Cooperative (Fast Close)</option>
              </select>
            </div>
          </div>

          <div className="mt-4">
            <label className="block text-xs font-semibold text-slate-600">Description</label>
            <textarea
              rows={3}
              required
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Image URL or Upload</label>
              <div className="mt-1 flex gap-2">
                <input
                  type="text"
                  value={imageUrl}
                  onChange={(e) => setImageUrl(e.target.value)}
                  placeholder="https://... or upload"
                  className="flex-1 rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100">
                  <Upload className="h-3.5 w-3.5" />
                  Upload
                  <input type="file" accept="image/*" onChange={handleImageUpload} className="hidden" />
                </label>
              </div>
            </div>
            <label className="mt-5 flex items-center gap-2 text-sm font-medium text-slate-700">
              <input
                type="checkbox"
                checked={negotiationEnabled}
                onChange={(e) => setNegotiationEnabled(e.target.checked)}
                className="h-4 w-4 rounded text-ai-600"
              />
              Enable AI Price Negotiation
            </label>
          </div>

          <div className="mt-5 flex gap-3">
            <button
              type="submit"
              disabled={saving}
              className="rounded-xl bg-navy-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-50"
            >
              {saving ? 'Saving...' : editingId ? 'Update Product' : 'Create Product'}
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="mt-8 text-sm text-slate-500">Loading your products...</div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          {products.map((p) => (
            <div key={p.id} className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-xs font-semibold text-ai-600">{p.category}</span>
                    <h3 className="text-base font-bold text-navy-900">{p.name}</h3>
                  </div>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                    Stock: {p.stock}
                  </span>
                </div>
                <p className="mt-2 line-clamp-2 text-sm text-slate-600">{p.description}</p>
                <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-xs">
                  <div>
                    <p className="text-slate-400">Listed</p>
                    <p className="font-bold text-navy-900">{formatINR(p.listed_price)}</p>
                  </div>
                  <div>
                    <p className="text-slate-400">Private Floor</p>
                    <p className="font-bold text-ai-700">{formatINR(p.min_acceptable_price)}</p>
                  </div>
                  <div>
                    <p className="text-slate-400">Strategy</p>
                    <p className="font-bold capitalize text-navy-900">{p.preferred_strategy}</p>
                  </div>
                </div>
              </div>
              <div className="mt-4 flex justify-end gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => startEdit(p)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Edit2 className="h-3.5 w-3.5" />
                  Edit
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(p.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
