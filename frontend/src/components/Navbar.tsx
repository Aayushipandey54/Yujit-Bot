import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bot,
  Briefcase,
  LogOut,
  MessageSquare,
  Package,
  Sliders,
  Sparkles,
  Store,
  User as UserIcon,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function Navbar() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const isActive = (path: string) =>
    location.pathname === path || location.pathname.startsWith(path + '/')
      ? 'bg-ai-50 text-ai-700 font-semibold'
      : 'text-slate-600 hover:text-navy-900 hover:bg-slate-100';

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-8">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-ai-600 to-navy-900 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <span className="text-lg font-extrabold tracking-tight text-navy-900">YUJIT</span>
              <span className="ml-1.5 hidden rounded-full bg-ai-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-ai-700 sm:inline-block">
                AI Marketplace
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            <Link to="/marketplace" className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm transition ${isActive('/marketplace')}`}>
              <Store className="h-4 w-4" />
              Marketplace
            </Link>
            {user && (
              <>
                <Link
                  to={user.role === 'seller' ? '/seller/dashboard' : '/buyer/dashboard'}
                  className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm transition ${isActive(
                    user.role === 'seller' ? '/seller/dashboard' : '/buyer/dashboard'
                  )}`}
                >
                  <BarChart3 className="h-4 w-4" />
                  Dashboard
                </Link>
                {user.role === 'seller' && (
                  <Link to="/seller/products" className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm transition ${isActive('/seller/products')}`}>
                    <Package className="h-4 w-4" />
                    My Products
                  </Link>
                )}
                <Link to="/negotiations" className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm transition ${isActive('/negotiations')}`}>
                  <MessageSquare className="h-4 w-4" />
                  Negotiations
                </Link>
                <Link to="/simulator" className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm transition ${isActive('/simulator')}`}>
                  <Sliders className="h-4 w-4" />
                  Simulator
                </Link>
              </>
            )}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <Link
                to="/profile"
                className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-medium text-navy-900 hover:bg-slate-100"
              >
                {user.role === 'seller' ? (
                  <Briefcase className="h-4 w-4 text-ai-600" />
                ) : (
                  <UserIcon className="h-4 w-4 text-ai-600" />
                )}
                <span className="hidden sm:inline">{user.full_name}</span>
                <span className="rounded bg-ai-100 px-1.5 py-0.5 text-[11px] font-semibold uppercase text-ai-700">
                  {user.role}
                </span>
              </Link>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-navy-900"
              >
                <LogOut className="h-4 w-4" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link to="/login" className="rounded-lg px-3.5 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-100">
                Log in
              </Link>
              <Link
                to="/signup"
                className="inline-flex items-center gap-1.5 rounded-lg bg-ai-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-ai-700"
              >
                <Bot className="h-4 w-4" />
                Get Started
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
