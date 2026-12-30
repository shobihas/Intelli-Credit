import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { LogIn, Lock, Mail, AlertCircle, ShieldCheck, Loader2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const ROLE_HOME = {
  tech_support: '/admin',
  manager: '/manager',
  employee: '/',
};

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      const redirectTo = location.state?.from || ROLE_HOME[user.role] || '/';
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[calc(100vh-104px)] gradient-hero flex items-center justify-center px-4 py-16 relative overflow-hidden">
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent-500/40 to-transparent"></div>
      </div>
      <div className="w-full max-w-md relative">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center p-3 bg-white/5 ring-1 ring-white/10 rounded-2xl mb-4">
            <ShieldCheck className="h-7 w-7 text-success-500" />
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Sign in to Intelli-Credit</h1>
          <p className="text-navy-400 text-sm mt-1.5">Manager, Employee &amp; Tech Support access</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-white rounded-2xl shadow-card-lg p-8 space-y-5">
          {error && (
            <div className="flex items-start space-x-2 p-3 bg-danger-50 border border-danger-200 rounded-lg">
              <AlertCircle className="h-4 w-4 text-danger-600 flex-shrink-0 mt-0.5" />
              <p className="text-sm text-danger-700">{error}</p>
            </div>
          )}
          <div>
            <label className="form-label">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-navy-400" />
              <input
                type="email"
                required
                autoFocus
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="form-input !pl-10"
              />
            </div>
          </div>
          <div>
            <label className="form-label">Password</label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-navy-400" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="form-input !pl-10"
              />
            </div>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full !py-3">
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <LogIn className="h-4 w-4 mr-2" />}
            <span>{loading ? 'Signing in...' : 'Sign In'}</span>
          </button>
          <p className="text-center text-sm text-navy-500 pt-1">
            New to Intelli-Credit? Contact Tech Support to have your account provisioned.
          </p>
        </form>

        <div className="trust-strip !text-navy-500 justify-center mt-6">
          <Lock className="h-3 w-3" />
          <span>Passwords stored as hashes · Role-based access control</span>
        </div>
      </div>
    </div>
  );
}
