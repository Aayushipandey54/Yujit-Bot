import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Filter, Package, Search, Sparkles, Tag } from 'lucide-react';
import { api, formatINR } from '../services/api';
import type { Product } from '../types';

const CATEGORIES = ['All', 'Laptops', 'Audio', 'Monitors', 'Accessories', 'Electronics'];

export function MarketplacePage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [maxPrice, setMaxPrice] = useState('');
  const [negotiableOnly, setNegotiableOnly] = useState(false);
  const [sortBy, setSortBy] = useState('newest');

  const fetchProducts = async () => {
    setLoading(true);
    try {
      const params: Record<string, string | boolean | number> = { sort_by: sortBy };
      if (search.trim()) params.search = search.trim();
      if (category !== 'All') params.category = category;
      if (maxPrice) params.max_price = Number(maxPrice);
      if (negotiableOnly) params.negotiable_only = true;
      const res = await api.get<Product[]>('/products', { params });
      setProducts(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, [category, negotiableOnly, sortBy]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 sm:text-3xl">Marketplace</h1>
          <p className="mt-1 text-sm text-slate-600">
            Discover products and start AI-assisted price negotiations directly with sellers.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-navy-900 focus:border-ai-500 focus:outline-none"
          >
            <option value="newest">Newest First</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="name">Name (A-Z)</option>
          </select>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="grid gap-3 md:grid-cols-4">
          <div className="relative md:col-span-2">
            <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && fetchProducts()}
              placeholder="Search laptops, headphones, monitors..."
              className="w-full rounded-xl border border-slate-200 py-2.5 pl-10 pr-24 text-sm focus:border-ai-500 focus:outline-none"
            />
            <button
              type="button"
              onClick={fetchProducts}
              className="absolute right-1.5 top-1.5 rounded-lg bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-800"
            >
              Search
            </button>
          </div>

          <div className="relative">
            <Filter className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input
              type="number"
              min={0}
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              onBlur={fetchProducts}
              placeholder="Max Price (₹)"
              className="w-full rounded-xl border border-slate-200 py-2.5 pl-10 pr-3 text-sm focus:border-ai-500 focus:outline-none"
            />
          </div>

          <label className="flex cursor-pointer items-center gap-2.5 rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50">
            <input
              type="checkbox"
              checked={negotiableOnly}
              onChange={(e) => setNegotiableOnly(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-ai-600 focus:ring-ai-500"
            />
            Negotiable Only
          </label>
        </div>

        <div className="mt-3 flex flex-wrap gap-2">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-full px-3.5 py-1 text-xs font-semibold transition ${
                category === cat
                  ? 'bg-ai-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Product Grid */}
      {loading ? (
        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-80 animate-pulse rounded-2xl border border-slate-200 bg-white" />
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="mt-12 rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <Package className="mx-auto h-10 w-10 text-slate-400" />
          <h3 className="mt-3 text-base font-semibold text-navy-900">No products match your filters</h3>
          <p className="mt-1 text-sm text-slate-500">Try clearing your search or selecting another category.</p>
        </div>
      ) : (
        <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((product) => (
            <Link
              key={product.id}
              to={`/products/${product.id}`}
              className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-0.5 hover:border-ai-300 hover:shadow-md"
            >
              <div className="relative h-48 w-full overflow-hidden bg-slate-100">
                {product.images?.[0] ? (
                  <img
                    src={product.images[0]}
                    alt={product.name}
                    className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                  />
                ) : (
                  <div className="flex h-full items-center justify-center text-slate-400">
                    <Package className="h-10 w-10" />
                  </div>
                )}
                {product.negotiation_enabled && (
                  <span className="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-ai-600/95 px-2.5 py-1 text-[11px] font-semibold text-white shadow">
                    <Sparkles className="h-3 w-3" />
                    AI Negotiable
                  </span>
                )}
              </div>

              <div className="flex flex-1 flex-col p-5">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1 font-medium text-ai-700">
                    <Tag className="h-3 w-3" />
                    {product.category}
                  </span>
                  <span>{product.stock} in stock</span>
                </div>
                <h3 className="mt-2 text-base font-bold text-navy-900 group-hover:text-ai-700">
                  {product.name}
                </h3>
                <p className="mt-1.5 line-clamp-2 flex-1 text-sm text-slate-600">
                  {product.description}
                </p>
                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                  <div>
                    <p className="text-[11px] uppercase tracking-wider text-slate-400">Listed Price</p>
                    <p className="text-lg font-extrabold text-navy-900">{formatINR(product.listed_price)}</p>
                  </div>
                  <span className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-navy-900 group-hover:bg-ai-600 group-hover:text-white">
                    View &amp; Negotiate
                  </span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
