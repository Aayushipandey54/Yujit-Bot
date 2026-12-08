import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Briefcase, Sparkles, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function SignupPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState<'buyer' | 'seller'>('buyer');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [targetBudget, setTargetBudget] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = await register({
        email,
        password,
        full_name: fullName,
        role,
        company_name: role === 'seller' && companyName ? companyName : undefined,
        target_budget: role === 'buyer' && targetBudget ? Number(targetBudget) : undefined,
      });
      navigate(user.role === 'seller' ? '/seller/dashboard' : '/buyer/dashboard');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Registration failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-12">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex items-center gap-2 text-ai-600">
          <Sparkles className="h-5 w-5" />
          <span className="text-xs font-bold uppercase tracking-wider">Join Yujit</span>
        </div>
        <h1 className="mt-2 text-2xl font-bold text-navy-900">Create your account</h1>
        <p className="mt-1 text-sm text-slate-600">Choose whether you want to buy or sell on Yujit.</p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setRole('buyer')}
              className={`flex items-center justify-center gap-2 rounded-xl border py-2.5 text-sm font-semibold transition ${
                role === 'buyer'
                  ? 'border-ai-600 bg-ai-50 text-ai-700'
                  : 'border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              <UserIcon className="h-4 w-4" />
              Buyer
            </button>
            <button
              type="button"
              onClick={() => setRole('seller')}
              className={`flex items-center justify-center gap-2 rounded-xl border py-2.5 text-sm font-semibold transition ${
                role === 'seller'
                  ? 'border-ai-600 bg-ai-50 text-ai-700'
                  : 'border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Briefcase className="h-4 w-4" />
              Seller
            </button>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Full Name</label>
            <input
              type="text"
              required
              minLength={2}
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Priya Sharma"
              className="mt-1 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-ai-500 focus:outline-none focus:ring-2 focus:ring-ai-100"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="mt-1 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-ai-500 focus:outline-none focus:ring-2 focus:ring-ai-100"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Password</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              className="mt-1 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-ai-500 focus:outline-none focus:ring-2 focus:ring-ai-100"
            />
          </div>

          {role === 'seller' ? (
            <div>
              <label className="block text-sm font-medium text-slate-700">Company / Store Name (optional)</label>
              <input
                type="text"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="Aarav Electronics"
                className="mt-1 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-ai-500 focus:outline-none focus:ring-2 focus:ring-ai-100"
              />
            </div>
          ) : (
            <div>
              <label className="block text-sm font-medium text-slate-700">Default Target Budget ₹ (optional)</label>
              <input
                type="number"
                min={1}
                value={targetBudget}
                onChange={(e) => setTargetBudget(e.target.value)}
                placeholder="48000"
                className="mt-1 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-ai-500 focus:outline-none focus:ring-2 focus:ring-ai-100"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-ai-600 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-ai-700 disabled:opacity-60"
          >
            {submitting ? 'Creating account...' : `Create ${role === 'seller' ? 'Seller' : 'Buyer'} Account`}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-ai-600 hover:text-ai-700">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
