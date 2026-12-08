import React, { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Bot,
  CheckCircle2,
  Clock,
  Send,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  UserPlus,
  Users,
  XCircle,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, formatINR, getWebSocketUrl } from '../services/api';
import type { Negotiation } from '../types';

export function NegotiationRoomPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();

  const [neg, setNeg] = useState<Negotiation | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [messageText, setMessageText] = useState('');
  const [sendingMsg, setSendingMsg] = useState(false);

  const [offerAmount, setOfferAmount] = useState('');
  const [offerQty, setOfferQty] = useState(1);
  const [deliveryPref, setDeliveryPref] = useState('');
  const [submittingOffer, setSubmittingOffer] = useState(false);

  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteMsg, setInviteMsg] = useState('');
  const [wsConnected, setWsConnected] = useState(false);

  const chatEndRef = useRef<HTMLDivElement | null>(null);

  const fetchRoom = async () => {
    try {
      const res = await api.get<Negotiation>(`/negotiations/${id}`);
      setNeg(res.data);
      setOfferQty(res.data.quantity || 1);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load negotiation room');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRoom();
  }, [id]);

  useEffect(() => {
    if (!id) return;
    const ws = new WebSocket(getWebSocketUrl(Number(id)));
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.negotiation) {
          setNeg(data.negotiation);
        }
      } catch {
        // ignore malformed frames
      }
    };
    return () => ws.close();
  }, [id]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [neg?.messages?.length]);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!messageText.trim() || !neg) return;
    setSendingMsg(true);
    setError('');
    try {
      const res = await api.post<{ negotiation: Negotiation }>(`/negotiations/${neg.id}/messages`, {
        content: messageText.trim(),
      });
      setNeg(res.data.negotiation);
      setMessageText('');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to send message');
    } finally {
      setSendingMsg(false);
    }
  };

  const handleSubmitOffer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!offerAmount || !neg) return;
    setSubmittingOffer(true);
    setError('');
    try {
      const res = await api.post<Negotiation>(`/negotiations/${neg.id}/offers`, {
        amount: Number(offerAmount),
        quantity: offerQty,
        delivery_preference: deliveryPref.trim() || undefined,
      });
      setNeg(res.data);
      setOfferAmount('');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to submit offer');
    } finally {
      setSubmittingOffer(false);
    }
  };

  const handleAccept = async () => {
    if (!neg) return;
    setError('');
    try {
      const res = await api.post<Negotiation>(`/negotiations/${neg.id}/accept`);
      setNeg(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not accept offer');
    }
  };

  const handleReject = async (closeRoom = false) => {
    if (!neg) return;
    setError('');
    try {
      const res = await api.post<Negotiation>(
        `/negotiations/${neg.id}/reject?close_negotiation=${closeRoom}`
      );
      setNeg(res.data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not reject offer');
    }
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail.trim() || !neg) return;
    setInviteMsg('');
    try {
      await api.post(`/negotiations/${neg.id}/invite`, { email: inviteEmail.trim() });
      setInviteMsg(`Invitation sent to ${inviteEmail.trim()}`);
      setInviteEmail('');
      fetchRoom();
    } catch (err: any) {
      setInviteMsg(err?.response?.data?.detail || 'Failed to invite collaborator');
    }
  };

  if (loading) {
    return <div className="mx-auto max-w-7xl p-8 text-sm text-slate-500">Loading negotiation room...</div>;
  }

  if (!neg) {
    return (
      <div className="mx-auto max-w-7xl p-8">
        <p className="text-red-600">{error || 'Negotiation room not found'}</p>
        <Link to="/negotiations" className="mt-3 inline-block text-sm font-semibold text-ai-600">
          Back to Negotiations
        </Link>
      </div>
    );
  }

  const myParticipant = neg.participants.find((p) => p.user_id === user?.id);
  const myRole = myParticipant?.role || (user?.id === neg.seller_id ? 'seller' : 'buyer');
  const isCollaborator = myRole === 'collaborator';
  const latestPendingOffer = [...neg.offers].reverse().find((o) => o.status === 'pending');
  const canAcceptPending =
    neg.status === 'active' &&
    !isCollaborator &&
    latestPendingOffer &&
    (latestPendingOffer.proposer_role === 'ai' || latestPendingOffer.proposed_by_id !== user?.id);

  const latestAiMsg = [...neg.messages].reverse().find((m) => m.sender_type === 'ai_assistant');

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div>
          <Link to="/negotiations" className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-navy-900">
            <ArrowLeft className="h-3.5 w-3.5" />
            All Negotiations
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-3">
            <h1 className="text-xl font-bold text-navy-900">{neg.product?.name || `Negotiation #${neg.id}`}</h1>
            <span
              className={`rounded-full px-3 py-0.5 text-xs font-semibold uppercase ${
                neg.status === 'accepted'
                  ? 'bg-emerald-50 text-emerald-700'
                  : neg.status === 'active'
                  ? 'bg-ai-50 text-ai-700'
                  : 'bg-red-50 text-red-700'
              }`}
            >
              {neg.status}
            </span>
            <span className="flex items-center gap-1 text-xs text-slate-500">
              <span className={`h-2 w-2 rounded-full ${wsConnected ? 'bg-emerald-500' : 'bg-slate-300'}`} />
              {wsConnected ? 'Live Sync' : 'Connecting...'}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Buyer: <strong>{neg.buyer_name}</strong> · Seller: <strong>{neg.seller_name}</strong> · Round {neg.round_count}/{neg.max_rounds}
          </p>
        </div>

        <div className="flex items-center gap-6">
          <div className="text-right">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">Listed Price</p>
            <p className="text-lg font-bold text-navy-900">{formatINR(neg.product?.listed_price)}</p>
          </div>
          <div className="text-right">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">Current Offer</p>
            <p className="text-lg font-extrabold text-ai-600">{formatINR(neg.current_offer_price)}</p>
          </div>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Deal Intelligence Summary Banner when accepted */}
      {neg.deal && (
        <div className="mt-4 rounded-2xl border border-emerald-200 bg-emerald-50/70 p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <CheckCircle2 className="h-6 w-6 text-emerald-600" />
              <div>
                <h2 className="text-base font-bold text-emerald-900">Deal Finalized — AI Deal Intelligence</h2>
                <p className="text-sm text-emerald-800">{neg.deal.ai_summary}</p>
              </div>
            </div>
            <div className="flex gap-6 text-sm">
              <div>
                <p className="text-xs text-emerald-700">Final Price</p>
                <p className="font-extrabold text-emerald-900">{formatINR(neg.deal.final_price)}</p>
              </div>
              <div>
                <p className="text-xs text-emerald-700">Savings / Discount</p>
                <p className="flex items-center gap-1 font-extrabold text-emerald-900">
                  <TrendingDown className="h-4 w-4" />
                  {formatINR(neg.deal.buyer_savings)} ({neg.deal.discount_pct}%)
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Main Workspace Grid */}
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        {/* Left/Center (2 cols): Conversation + Offer Actions */}
        <div className="flex flex-col gap-6 lg:col-span-2">
          {/* Messages */}
          <div className="flex h-[460px] flex-col rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-100 px-5 py-3.5 text-sm font-bold text-navy-900">
              Negotiation Room Discussion
            </div>
            <div className="flex-1 space-y-3 overflow-y-auto p-5">
              {neg.messages.map((m) => {
                const isAi = m.sender_type === 'ai_assistant';
                const isSystem = m.sender_type === 'system';
                const isMe = m.sender_id === user?.id;

                if (isSystem) {
                  return (
                    <div key={m.id} className="rounded-xl bg-slate-100 px-4 py-2 text-center text-xs font-medium text-slate-600">
                      {m.content}
                    </div>
                  );
                }

                return (
                  <div
                    key={m.id}
                    className={`flex flex-col ${isMe ? 'items-end' : 'items-start'}`}
                  >
                    <div className="mb-1 flex items-center gap-1.5 text-[11px] text-slate-500">
                      {isAi && <Bot className="h-3.5 w-3.5 text-ai-600" />}
                      <span className="font-semibold text-slate-700">
                        {isAi ? 'Yujit AI Assistant' : m.sender_name || 'Participant'}
                      </span>
                      {m.detected_intent && (
                        <span className="rounded bg-ai-50 px-1.5 py-0.5 text-[10px] font-semibold text-ai-700">
                          {m.detected_intent}
                        </span>
                      )}
                    </div>
                    <div
                      className={`max-w-[82%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                        isAi
                          ? 'border border-ai-200 bg-ai-50/70 text-navy-900'
                          : isMe
                          ? 'bg-navy-900 text-white'
                          : 'border border-slate-200 bg-slate-50 text-navy-900'
                      }`}
                    >
                      {m.content}
                    </div>
                  </div>
                );
              })}
              <div ref={chatEndRef} />
            </div>

            {neg.status === 'active' && (
              <form onSubmit={handleSendMessage} className="flex gap-2 border-t border-slate-100 p-3.5">
                <input
                  type="text"
                  value={messageText}
                  onChange={(e) => setMessageText(e.target.value)}
                  placeholder={
                    isCollaborator
                      ? 'Add a suggestion or comment for the room...'
                      : 'Type a message, e.g. "I can pay ₹49,500 if delivered by Friday"...'
                  }
                  className="flex-1 rounded-xl border border-slate-200 px-3.5 py-2 text-sm focus:border-ai-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={sendingMsg || !messageText.trim()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-ai-600 px-4 py-2 text-sm font-semibold text-white hover:bg-ai-700 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" />
                  Send
                </button>
              </form>
            )}
          </div>

          {/* Formal Offer & Accept/Reject Controls */}
          {neg.status === 'active' && !isCollaborator && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-sm font-bold text-navy-900">Formal Offer &amp; Deal Actions</h3>
                  <p className="text-xs text-slate-500">
                    {latestPendingOffer
                      ? `Pending offer: ${formatINR(latestPendingOffer.amount)} by ${latestPendingOffer.proposer_role.toUpperCase()}`
                      : 'No pending offer yet. Submit an offer below.'}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {canAcceptPending && (
                    <button
                      type="button"
                      onClick={handleAccept}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                    >
                      <CheckCircle2 className="h-4 w-4" />
                      Accept {formatINR(latestPendingOffer?.amount)}
                    </button>
                  )}
                  {latestPendingOffer && (
                    <button
                      type="button"
                      onClick={() => handleReject(false)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-semibold text-red-700 hover:bg-red-100"
                    >
                      <XCircle className="h-4 w-4" />
                      Reject Offer
                    </button>
                  )}
                </div>
              </div>

              <form onSubmit={handleSubmitOffer} className="mt-4 grid gap-3 sm:grid-cols-4">
                <div>
                  <label className="block text-xs font-medium text-slate-600">Offer Price (₹)</label>
                  <input
                    type="number"
                    required
                    min={1}
                    value={offerAmount}
                    onChange={(e) => setOfferAmount(e.target.value)}
                    placeholder="49500"
                    className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-ai-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600">Quantity</label>
                  <input
                    type="number"
                    min={1}
                    value={offerQty}
                    onChange={(e) => setOfferQty(Math.max(1, Number(e.target.value)))}
                    className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-ai-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600">Delivery Note</label>
                  <input
                    type="text"
                    value={deliveryPref}
                    onChange={(e) => setDeliveryPref(e.target.value)}
                    placeholder="by Friday"
                    className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-ai-500 focus:outline-none"
                  />
                </div>
                <div className="flex items-end">
                  <button
                    type="submit"
                    disabled={submittingOffer}
                    className="w-full rounded-xl bg-navy-900 py-2 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-50"
                  >
                    {submittingOffer ? 'Submitting...' : myRole === 'seller' ? 'Send Counter-Offer' : 'Submit Offer'}
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>

        {/* Right Sidebar: AI Insights Panel + Offer Timeline + Participants */}
        <div className="space-y-6">
          {/* AI Insights Panel */}
          <div className="rounded-2xl border border-ai-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2 text-ai-700">
              <Sparkles className="h-4 w-4" />
              <h3 className="text-sm font-bold">AI Negotiation Insights</h3>
            </div>
            <div className="mt-4 space-y-3 text-xs">
              <div className="flex items-center justify-between rounded-xl bg-ai-50 px-3.5 py-2.5">
                <span className="font-medium text-slate-600">AI Recommended Price</span>
                <span className="text-sm font-extrabold text-ai-700">
                  {formatINR(neg.ai_recommended_price)}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2">
                <span className="text-slate-500">Latest Detected Intent</span>
                <span className="font-semibold text-navy-900">
                  {latestAiMsg?.detected_intent || 'awaiting_message'}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2">
                <span className="text-slate-500">Buyer Sentiment</span>
                <span className="font-semibold text-navy-900">
                  {latestAiMsg?.sentiment || 'interested'}
                </span>
              </div>
              {latestAiMsg?.extracted_entities && Object.keys(latestAiMsg.extracted_entities).length > 0 && (
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <p className="font-semibold text-slate-700">Extracted Entities</p>
                  <pre className="mt-1 overflow-x-auto text-[11px] text-slate-600">
                    {JSON.stringify(latestAiMsg.extracted_entities, null, 2)}
                  </pre>
                </div>
              )}
              <p className="flex items-center gap-1.5 text-[11px] text-slate-500">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                Seller minimum price constraints enforced by backend.
              </p>
            </div>
          </div>

          {/* Shared Offer Timeline */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="flex items-center gap-2 text-sm font-bold text-navy-900">
              <Clock className="h-4 w-4 text-slate-400" />
              Offer Timeline
            </h3>
            <div className="mt-3 space-y-2.5">
              {neg.offers.length === 0 ? (
                <p className="text-xs text-slate-500">No offers recorded yet.</p>
              ) : (
                neg.offers.map((o) => (
                  <div
                    key={o.id}
                    className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
                  >
                    <div>
                      <span className="font-semibold uppercase text-navy-900">{o.proposer_role}</span>
                      <span className="ml-1.5 text-slate-500">· R{o.round_number}</span>
                      {o.delivery_preference && (
                        <p className="text-[11px] text-slate-500">{o.delivery_preference}</p>
                      )}
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-navy-900">{formatINR(o.amount)}</p>
                      <span
                        className={`text-[10px] font-semibold uppercase ${
                          o.status === 'accepted'
                            ? 'text-emerald-600'
                            : o.status === 'pending'
                            ? 'text-ai-600'
                            : 'text-slate-400'
                        }`}
                      >
                        {o.status}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Participants & Collaborator Invite */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="flex items-center gap-2 text-sm font-bold text-navy-900">
              <Users className="h-4 w-4 text-slate-400" />
              Participants ({neg.participants.length})
            </h3>
            <div className="mt-3 space-y-2">
              {neg.participants.map((p) => (
                <div key={p.id} className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">{p.full_name}</span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600">
                    {p.role}
                  </span>
                </div>
              ))}
            </div>

            {!isCollaborator && neg.status === 'active' && (
              <form onSubmit={handleInvite} className="mt-4 border-t border-slate-100 pt-3">
                <label className="block text-xs font-semibold text-slate-600">Invite Collaborator</label>
                <div className="mt-1.5 flex gap-2">
                  <input
                    type="email"
                    required
                    value={inviteEmail}
                    onChange={(e) => setInviteEmail(e.target.value)}
                    placeholder="advisor@yujit.demo"
                    className="flex-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs focus:border-ai-500 focus:outline-none"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    <UserPlus className="h-3.5 w-3.5" />
                    Invite
                  </button>
                </div>
                {inviteMsg && <p className="mt-1.5 text-[11px] text-ai-700">{inviteMsg}</p>}
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
