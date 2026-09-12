import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Home, PlusCircle, BarChart3, Users, Info, Mail, Menu, X, ShieldCheck, Lock,
  ClipboardList, Settings, LogOut, UserCircle, LogIn,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const APP_NAV_LINKS = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/analyzer', label: 'Analyzer', icon: BarChart3 },
  { to: '/new-company', label: 'New Analysis', icon: PlusCircle },
  { to: '/about', label: 'About', icon: Info },
  { to: '/team', label: 'Team', icon: Users },
  { to: '/contact', label: 'Contact', icon: Mail },
];

const ROLE_LINKS = {
  manager: [{ to: '/manager', label: 'Approvals', icon: ClipboardList }],
  tech_support: [{ to: '/admin', label: 'Admin', icon: Settings }],
};

const ROLE_LABEL = { employee: 'Employee', manager: 'Manager', tech_support: 'Tech Support' };

function LeafLogo({ className = "h-8 w-8" }) {
  return (
    <svg viewBox="0 0 64 64" className={className} fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="lg1" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#102a43"/>
          <stop offset="100%" stopColor="#3b82f6"/>
        </linearGradient>
        <linearGradient id="lg2" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#2563eb"/>
          <stop offset="100%" stopColor="#60a5fa"/>
        </linearGradient>
      </defs>
      <path d="M32 4 C12 18 8 38 32 60 C56 38 52 18 32 4Z" fill="url(#lg1)" opacity="0.9"/>
      <circle cx="32" cy="18" r="3" fill="url(#lg2)"/>
      <circle cx="22" cy="30" r="2.5" fill="url(#lg2)"/>
      <circle cx="42" cy="30" r="2.5" fill="url(#lg2)"/>
      <circle cx="27" cy="42" r="2.5" fill="url(#lg2)"/>
      <circle cx="37" cy="42" r="2.5" fill="url(#lg2)"/>
      <circle cx="32" cy="52" r="2" fill="url(#lg2)"/>
      <line x1="32" y1="18" x2="22" y2="30" stroke="#93c5fd" strokeWidth="1" opacity="0.7"/>
      <line x1="32" y1="18" x2="42" y2="30" stroke="#93c5fd" strokeWidth="1" opacity="0.7"/>
      <line x1="22" y1="30" x2="27" y2="42" stroke="#93c5fd" strokeWidth="1" opacity="0.7"/>
      <line x1="42" y1="30" x2="37" y2="42" stroke="#93c5fd" strokeWidth="1" opacity="0.7"/>
      <line x1="22" y1="30" x2="42" y2="30" stroke="#93c5fd" strokeWidth="0.8" opacity="0.5"/>
      <line x1="27" y1="42" x2="37" y2="42" stroke="#93c5fd" strokeWidth="0.8" opacity="0.5"/>
      <line x1="27" y1="42" x2="32" y2="52" stroke="#93c5fd" strokeWidth="1" opacity="0.7"/>
      <line x1="37" y1="42" x2="32" y2="52" stroke="#93c5fd" strokeWidth="1" opacity="0.7"/>
    </svg>
  );
}

export default function Layout({ children }) {
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();

  const isActive = (path) => {
    if (path === '/') return location.pathname === '/';
    return location.pathname.startsWith(path);
  };

  const navLinks = user
    ? [...(ROLE_LINKS[user.role] || []), ...APP_NAV_LINKS]
    : [];

  return (
    <div className="min-h-screen bg-navy-50 flex flex-col">
      {/* Trust Strip */}
      <div className="bg-navy-950 text-navy-400 text-[11px] py-1.5 px-4 flex justify-between items-center border-b border-white/5">
        <span className="flex items-center gap-1.5">
          <ShieldCheck className="h-3 w-3 text-success-500" />
          <span>Corporate Credit Decisioning Engine</span>
        </span>
        <span className="hidden sm:flex items-center gap-1.5">
          <Lock className="h-3 w-3" />
          <span>Encrypted &bull; RBI IRAC Compliant</span>
        </span>
      </div>

      {/* Main Navigation */}
      <nav className="bg-navy-950 text-white sticky top-0 z-50 border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link to="/" className="flex items-center space-x-2.5 group flex-shrink-0">
              <LeafLogo className="h-8 w-8" />
              <div className="flex flex-col">
                <span className="text-[15px] font-bold tracking-tight leading-none text-white">
                  Intelli-Credit
                </span>
                <span className="text-[10px] text-navy-400 font-medium tracking-wider uppercase">
                  Credit Decisioning
                </span>
              </div>
            </Link>

            {/* Desktop Nav */}
            <div className="hidden md:flex items-center h-16 overflow-x-auto">
              {navLinks.map(({ to, label, icon: Icon }) => (
                <Link
                  key={to}
                  to={to}
                  className={`relative flex items-center space-x-1.5 h-16 px-3.5 text-[13px] font-medium tracking-tight transition-colors duration-150 whitespace-nowrap ${
                    isActive(to)
                      ? 'text-white'
                      : 'text-navy-400 hover:text-navy-100'
                  }`}
                >
                  <Icon className="h-[15px] w-[15px]" />
                  <span>{label}</span>
                  {isActive(to) && (
                    <span className="absolute left-3.5 right-3.5 bottom-0 h-[2px] bg-accent-500 rounded-full" />
                  )}
                </Link>
              ))}
            </div>

            {/* User Menu / Sign In */}
            <div className="hidden md:flex items-center flex-shrink-0 ml-3">
              {user ? (
                <div className="flex items-center gap-3 pl-3 border-l border-white/10">
                  <div className="text-right leading-none">
                    <p className="text-[13px] font-semibold text-white">{user.full_name}</p>
                    <p className="text-[10px] text-navy-400 uppercase tracking-wide mt-0.5">{ROLE_LABEL[user.role]}</p>
                  </div>
                  <div className="h-8 w-8 rounded-full bg-white/10 flex items-center justify-center">
                    <UserCircle className="h-5 w-5 text-navy-300" />
                  </div>
                  <button onClick={logout} title="Sign out" className="p-2 rounded-lg text-navy-400 hover:bg-white/5 hover:text-white transition">
                    <LogOut className="h-4 w-4" />
                  </button>
                </div>
              ) : (
                <Link to="/login" className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-white text-navy-900 text-[13px] font-semibold hover:bg-navy-100 transition">
                  <LogIn className="h-3.5 w-3.5" />
                  <span>Sign In</span>
                </Link>
              )}
            </div>

            {/* Mobile Toggle */}
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="md:hidden p-2 rounded-lg text-navy-300 hover:bg-white/5 transition"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Nav */}
        {mobileOpen && (
          <div className="md:hidden border-t border-white/10 pb-2">
            {user ? (
              <>
                <div className="flex items-center gap-2.5 px-4 py-3 border-b border-white/10">
                  <UserCircle className="h-6 w-6 text-navy-300" />
                  <div>
                    <p className="text-sm font-semibold text-white">{user.full_name}</p>
                    <p className="text-[10px] text-navy-400 uppercase tracking-wide">{ROLE_LABEL[user.role]}</p>
                  </div>
                </div>
                {navLinks.map(({ to, label, icon: Icon }) => (
                  <Link
                    key={to}
                    to={to}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center space-x-2.5 px-4 py-3 text-sm font-medium transition border-l-2 ${
                      isActive(to)
                        ? 'bg-white/5 text-white border-accent-500'
                        : 'text-navy-300 hover:bg-white/5 hover:text-white border-transparent'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{label}</span>
                  </Link>
                ))}
                <button
                  onClick={() => { setMobileOpen(false); logout(); }}
                  className="flex items-center space-x-2.5 px-4 py-3 text-sm font-medium text-navy-300 hover:bg-white/5 hover:text-white transition w-full border-l-2 border-transparent"
                >
                  <LogOut className="h-4 w-4" />
                  <span>Sign Out</span>
                </button>
              </>
            ) : (
              <Link
                to="/login"
                onClick={() => setMobileOpen(false)}
                className="flex items-center space-x-2.5 px-4 py-3 text-sm font-medium text-white"
              >
                <LogIn className="h-4 w-4" />
                <span>Sign In</span>
              </Link>
            )}
          </div>
        )}
      </nav>

      {/* Main Content */}
      <main className="flex-1">
        {children}
      </main>

      {/* Footer */}
      <footer className="bg-navy-950 text-navy-400 mt-auto border-t border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
            <div className="flex items-center space-x-2">
              <LeafLogo className="h-4 w-4" />
              <span className="text-navy-200 text-sm font-semibold">Intelli-Credit</span>
              <span className="text-navy-700 text-xs">|</span>
              <span className="text-xs text-navy-500">AI-Powered Credit Decisioning Engine</span>
            </div>
            <div className="flex items-center space-x-4 text-xs">
              <Link to="/about" className="hover:text-navy-200 transition">About</Link>
              <Link to="/analyzer" className="hover:text-navy-200 transition">Analyzer</Link>
              <Link to="/team" className="hover:text-navy-200 transition">Team</Link>
              <Link to="/contact" className="hover:text-navy-200 transition">Contact</Link>
              <span className="text-navy-700">|</span>
              <span className="text-navy-500">&copy; {new Date().getFullYear()} Intelli-Credit</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
