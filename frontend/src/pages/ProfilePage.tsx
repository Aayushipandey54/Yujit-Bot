import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Mail, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import type { Invitation } from '../types';

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [companyName, setCompanyName] = useState(user?.company_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [targetBudget, setTargetBudget] = useState(user?.target_budget ? String(user.target_budget) : '');
  const [defaultStrategy, setDefaultStrategy] = useState<'aggressive' | 'balanced' | 'cooperative'>(
    user?.default_strategy || 'balanced'
  );
  const [savedMsg, setSavedMsg] = useState('');
  const [invites, setInvites] = useState<Invitation[]>([]);

  useEffect(() => {
    api.get<Invitation[]>('/negotiations/invitations').then((res) => setInvites(res.data));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg('');
    await api.post('/auth/profile', {
      full_name: fullName,
      company_name: companyName || null,
      phone: phone || null,
      target_budget: targetBudget ? Number(targetBudget) : null,
      default_strategy: defaultStrategy,
    });
    await refreshUser();
    setSavedMsg('Profile updated successfully.');
  };

  const handleAcceptInvite = async (token: string) => {
    const res = await api.post(`/negotiations/invitations/${token}/accept`);
    navigate(`/negotiations/${res.data.id}`);
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
      <h1 className="text-2xl font-bold text-navy-900">Profile &amp; Collaboration Invitations</h1>

      <div className="mt-6 grid gap-6 md:grid-cols-2">
        <form onSubmit={handleSave} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2 text-navy-900">
            <UserIcon className="h-5 w-5 text-ai-600" />
            <h2 className="text-base font-bold">Account Settings</h2>
          </div>

          {savedMsg && (
            <div className="mt-3 flex items-center gap-1.5 rounded-xl bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
              {savedMsg}
            </div>
          )}

          <div className="mt-4 space-y-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Full Name</label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Company</label>
              <input
                type="text"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Phone</label>
              <input
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            {user?.role === 'buyer' && (
              <div>
                <label className="block text-xs font-semibold text-slate-600">Target Budget (₹)</label>
                <input
                  type="number"
                  value={targetBudget}
                  onChange={(e) => setTargetBudget(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
            )}
            <div>
              <label className="block text-xs font-semibold text-slate-600">Default Strategy</label>
              <select
                value={defaultStrategy}
                onChange={(e) => setDefaultStrategy(e.target.value as 'aggressive' | 'balanced' | 'cooperative')}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="aggressive">Aggressive</option>
                <option value="balanced">Balanced</option>
                <option value="cooperative">Cooperative</option>
              </select>
            </div>
            <button
              type="submit"
              className="w-full rounded-xl bg-ai-600 py-2.5 text-sm font-semibold text-white hover:bg-ai-700"
            >
              Save Changes
            </button>
          </div>
        </form>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2 text-navy-900">
            <Mail className="h-5 w-5 text-ai-600" />
            <h2 className="text-base font-bold">Room Invitations</h2>
          </div>
          {invites.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No pending collaboration invitations.</p>
          ) : (
            <div className="mt-4 space-y-3">
              {invites.map((inv) => (
                <div key={inv.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-sm">
                  <p className="font-bold text-navy-900">{inv.product_name || `Room #${inv.negotiation_id}`}</p>
                  <p className="text-xs text-slate-500">Invited by {inv.invited_by_name}</p>
                  <div className="mt-2.5 flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase text-ai-700">{inv.status}</span>
                    {inv.status === 'pending' && (
                      <button
                        type="button"
                        onClick={() => handleAcceptInvite(inv.token)}
                        className="rounded-lg bg-navy-900 px-3 py-1 text-xs font-semibold text-white hover:bg-navy-800"
                      >
                        Join Room
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
