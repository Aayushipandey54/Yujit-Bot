import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  Bot,
  CheckCircle2,
  Lock,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-2">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-ai-200 bg-ai-50 px-3.5 py-1.5 text-xs font-semibold text-ai-700">
                <Sparkles className="h-3.5 w-3.5" />
                DistilBERT NLP + Deterministic Offer Decision Engine
              </div>
              <h1 className="mt-6 text-4xl font-extrabold tracking-tight text-navy-900 sm:text-5xl">
                Negotiate smarter. Make data-driven offers.{' '}
                <span className="text-ai-600">Close better deals.</span>
              </h1>
              <p className="mt-5 text-lg leading-relaxed text-slate-600">
                Yujit transforms static product listings into intelligent, multi-party negotiation rooms.
                Buyers discover products and propose fair prices, sellers protect private profit floors,
                and our AI decision engine guides every counter-offer in real time.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  to="/marketplace"
                  className="inline-flex items-center gap-2 rounded-xl bg-navy-900 px-6 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-navy-800"
                >
                  Explore Marketplace
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to={user ? (user.role === 'seller' ? '/seller/dashboard' : '/buyer/dashboard') : '/signup'}
                  className="inline-flex items-center gap-2 rounded-xl border border-ai-200 bg-ai-50 px-6 py-3.5 text-sm font-semibold text-ai-700 hover:bg-ai-100"
                >
                  {user ? 'Go to Dashboard' : 'Create Free Account'}
                </Link>
              </div>
              <div className="mt-8 flex flex-wrap items-center gap-6 text-xs font-medium text-slate-500">
                <span className="flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-emerald-600" />
                  Zero min-price leakage
                </span>
                <span className="flex items-center gap-1.5">
                  <Users className="h-4 w-4 text-ai-600" />
                  Multi-party WebSocket rooms
                </span>
                <span className="flex items-center gap-1.5">
                  <BarChart3 className="h-4 w-4 text-navy-700" />
                  Real-time Deal Intelligence
                </span>
              </div>
            </div>

            {/* Interactive Preview Card */}
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-6 shadow-lg">
              <div className="flex items-center justify-between border-b border-slate-200 pb-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Live Negotiation Room</p>
                  <h3 className="text-base font-bold text-navy-900">Dell XPS 15 Business Laptop</h3>
                </div>
                <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                  Listed ₹55,000
                </span>
              </div>
              <div className="mt-4 space-y-3 text-sm">
                <div className="rounded-xl border border-slate-200 bg-white p-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="font-semibold text-navy-900">Buyer Proposal</span>
                    <span>Intent: budget_disclosure</span>
                  </div>
                  <p className="mt-1 text-slate-700">
                    "I like this laptop, but my budget is ₹46,000. Can you offer a better price?"
                  </p>
                </div>
                <div className="rounded-xl border border-ai-200 bg-ai-50/70 p-3.5">
                  <div className="flex items-center justify-between text-xs text-ai-700">
                    <span className="flex items-center gap-1 font-semibold">
                      <Bot className="h-3.5 w-3.5" />
                      Yujit AI Decision Engine
                    </span>
                    <span className="rounded bg-white px-2 py-0.5 font-semibold">COUNTER_OFFER</span>
                  </div>
                  <p className="mt-1 text-slate-800">
                    Recommended counter-offer: <strong>₹51,500</strong> — balances buyer budget sensitivity with seller margin rules.
                  </p>
                </div>
                <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4" />
                    Finalized Deal: ₹49,000
                  </span>
                  <span className="flex items-center gap-1 font-bold">
                    <TrendingDown className="h-3.5 w-3.5" />
                    Buyer Saved ₹6,000 (10.9%)
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-navy-900 sm:text-3xl">Built as a Complete AI Marketplace</h2>
          <p className="mt-2 text-slate-600">Every layer is engineered for transparent, data-driven deal making.</p>
        </div>
        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {[
            {
              icon: Bot,
              title: 'NLP + Deterministic Decision Engine',
              desc: 'DistilBERT intent classification, entity extraction, and sentiment signals feed a deterministic pricing engine.',
            },
            {
              icon: Lock,
              title: 'Private Seller Floor Protection',
              desc: 'Minimum acceptable prices never leave the backend. Every AI counter-offer and deal finalization enforces seller constraints.',
            },
            {
              icon: MessageSquare,
              title: 'Multi-Party Collaboration Rooms',
              desc: 'Invite advisors or teammates via secure tokens, chat over WebSockets, and track every offer on a shared timeline.',
            },
          ].map((item) => (
            <div key={item.title} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-ai-50 text-ai-600">
                <item.icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-navy-900">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
