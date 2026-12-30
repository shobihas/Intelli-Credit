import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getCompanies } from '../services/api';
import {
  Building2, ArrowRight, AlertTriangle, CheckCircle, Clock, TrendingUp,
  BarChart3, FileSearch, Brain, Landmark, ChevronRight, Globe, ShieldCheck,
  Lock, LogIn, UserPlus, ClipboardList, Settings, Upload, FileDown,
  Sparkles, PlusCircle,
} from 'lucide-react';

const ROLE_HOME = { tech_support: '/admin', manager: '/manager', employee: '/new-company' };

export default function HomePage() {
  const { user } = useAuth();
  return user ? <SignedInHome user={user} /> : <PublicHome />;
}

// ─── Public Landing (logged out) ───

function PublicHome() {
  return (
    <div>
      <section className="gradient-hero text-white py-24 px-4 relative overflow-hidden">
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent-500/40 to-transparent"></div>
          <div className="absolute top-0 right-0 w-[36rem] h-[36rem] -mr-48 -mt-48 border border-white/[0.04] rounded-full"></div>
          <div className="absolute top-0 right-0 w-[26rem] h-[26rem] -mr-32 -mt-32 border border-white/[0.04] rounded-full"></div>
        </div>
        <div className="max-w-5xl mx-auto relative text-center">
          <div className="inline-flex items-center space-x-2 bg-white/5 ring-1 ring-white/10 rounded-full px-3.5 py-1.5 mb-7">
            <ShieldCheck className="h-3.5 w-3.5 text-success-500" />
            <span className="text-xs font-semibold tracking-wide text-navy-200 uppercase">AI-Assisted Credit Appraisal</span>
          </div>
          <h1 className="text-4xl lg:text-6xl font-bold leading-[1.08] mb-6 tracking-tight">
            Corporate credit decisions,
            <span className="block text-accent-400">made explainable.</span>
          </h1>
          <p className="text-base lg:text-lg text-navy-300 mb-10 leading-relaxed max-w-2xl mx-auto">
            Intelli-Credit automates Credit Appraisal Memos for Indian mid-sized corporates —
            document intelligence, web research, and ML-driven lending recommendations,
            with a role-based workflow for your whole team.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link to="/login" className="btn-accent !px-7 !py-3">
              <LogIn className="h-4 w-4 mr-2" />
              <span>Sign In</span>
            </Link>
          </div>
          <div className="trust-strip !text-navy-500 justify-center mt-9">
            <Lock className="h-3 w-3" />
            <span>Role-based access · Activity log · Research linked to its sources</span>
          </div>
        </div>
      </section>

      {/* What it reads */}
      <section className="bg-white border-b border-navy-100 py-6 px-4">
        <div className="max-w-5xl mx-auto flex flex-wrap items-center justify-center gap-x-10 gap-y-3">
          {['Annual reports', 'GST returns', 'CIBIL reports', 'Bank statements', 'Amounts in lakhs and crores'].map((item) => (
            <span key={item} className="text-xs font-semibold text-navy-400 tracking-wide uppercase">{item}</span>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
        <div className="text-center mb-14">
          <span className="eyebrow">The Pipeline</span>
          <h2 className="text-3xl font-bold text-navy-900 mt-2 tracking-tight">From documents to a lending decision</h2>
          <p className="text-navy-500 mt-3 max-w-xl mx-auto">Four automated stages turn raw financial paperwork into an explained credit recommendation.</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 relative">
          <div className="hidden md:block absolute top-9 left-[12%] right-[12%] h-px bg-navy-200"></div>
          <StepCard step="01" icon={Upload} title="Ingest" desc="Upload annual reports, GST returns, CIBIL & bank statements — with OCR for scanned Hindi/English pages." />
          <StepCard step="02" icon={Brain} title="Analyze" desc="LangGraph agents review the financials, web research on promoters, and early warning signals." />
          <StepCard step="03" icon={BarChart3} title="Score" desc="The best of three ML models, trained on synthetic data, estimates default risk. SHAP shows the reasons." />
          <StepCard step="04" icon={FileDown} title="Decide" desc="A Credit Appraisal Memo in Word format, with the reasoning, terms, and recommendation." />
        </div>
      </section>

      {/* Built for Every Role */}
      <section className="bg-navy-50 border-y border-navy-100 py-20 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-14">
            <span className="eyebrow">Role-Based Access</span>
            <h2 className="text-3xl font-bold text-navy-900 mt-2 tracking-tight">Built for every role on your team</h2>
            <p className="text-navy-500 mt-3 max-w-xl mx-auto">Accounts are provisioned by Tech Support — access depends on the role.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <RoleCard
              icon={UserPlus}
              title="Employee"
              desc="Your account is provisioned by Tech Support. Sign in with the credentials you were given to run credit analyses."
              cta="Sign In"
              to="/login"
              color="navy"
            />
            <RoleCard
              icon={ClipboardList}
              title="Manager"
              desc="Review incoming employee requests and approve or reject them with a documented note."
              cta="Sign In"
              to="/login"
              color="warning"
            />
            <RoleCard
              icon={Settings}
              title="Tech Support"
              desc="Provision login accounts, assign roles, and manage credentials for the whole team."
              cta="Sign In"
              to="/login"
              color="info"
            />
          </div>
        </div>
      </section>

      {/* Three Pillars */}
      <section className="bg-navy-950 text-white py-20 px-4 relative overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/10 to-transparent"></div>
        <div className="max-w-7xl mx-auto text-center mb-12 relative">
          <span className="eyebrow !text-accent-400">Platform Architecture</span>
          <h2 className="text-3xl font-bold mt-2 mb-4 tracking-tight">Three Pillars of Analysis</h2>
          <p className="text-navy-400 max-w-2xl mx-auto text-sm">
            Our platform combines three critical dimensions to assess
            credit risk for Indian corporates.
          </p>
        </div>
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-8 relative">
          <PillarCard number="01" title="Data Ingestor" items={['PDF/OCR Hindi+English extraction', 'Reads GST and CIBIL figures from documents', 'Cross-source validation', 'OCR confidence score']} />
          <PillarCard number="02" title="Research Agent" items={['Web search summarised with LangChain', 'Searches for NCLT, SEBI and court cases', 'Web search on promoters', 'Sector & reputation analysis']} />
          <PillarCard number="03" title="Risk Engine" items={['Five Cs evaluation', 'Best of three models (RF/LR/GBT)', 'SHAP explainability', 'Flags SMA/NPA status found in documents']} />
        </div>
      </section>

      {/* Final CTA */}
      <section className="bg-white py-20 px-4">
        <div className="max-w-2xl mx-auto text-center">
          <div className="inline-flex items-center justify-center p-3 bg-navy-100 rounded-2xl mb-5">
            <Sparkles className="h-6 w-6 text-navy-700" />
          </div>
          <h2 className="text-2xl font-bold text-navy-900 tracking-tight mb-3">Ready to get started?</h2>
          <p className="text-navy-500 mb-8">Sign in with the credentials provisioned for you by Tech Support.</p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link to="/login" className="btn-primary !px-7 !py-3"><LogIn className="h-4 w-4 mr-2" /><span>Sign In</span></Link>
          </div>
        </div>
      </section>
    </div>
  );
}

function StepCard({ step, icon: Icon, title, desc }) {
  return (
    <div className="relative bg-white">
      <div className="flex flex-col items-center text-center">
        <div className="relative z-10 h-[72px] w-[72px] rounded-2xl bg-navy-900 text-white flex items-center justify-center shadow-card-lg mb-5">
          <Icon className="h-7 w-7" />
        </div>
        <span className="text-xs font-bold text-accent-600 tracking-widest mb-1.5">STEP {step}</span>
        <h3 className="font-bold text-navy-900 mb-2">{title}</h3>
        <p className="text-sm text-navy-500 leading-relaxed px-2">{desc}</p>
      </div>
    </div>
  );
}

function RoleCard({ icon: Icon, title, desc, cta, to, color }) {
  const colorMap = {
    navy: 'bg-navy-900 text-white',
    warning: 'bg-warning-500 text-white',
    info: 'bg-accent-600 text-white',
  };
  return (
    <div className="card p-8 flex flex-col">
      <div className={`h-12 w-12 rounded-xl flex items-center justify-center mb-5 ${colorMap[color]}`}>
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="text-lg font-bold text-navy-900 mb-2">{title}</h3>
      <p className="text-sm text-navy-500 leading-relaxed mb-6 flex-1">{desc}</p>
      <Link to={to} className="btn-secondary w-full justify-center !text-sm">
        <span>{cta}</span>
        <ArrowRight className="ml-2 h-3.5 w-3.5" />
      </Link>
    </div>
  );
}

function PillarCard({ number, title, items }) {
  return (
    <div className="bg-white/[0.03] rounded-2xl p-8 border border-white/[0.08] hover:border-accent-500/30 hover:bg-white/[0.04] transition">
      <span className="text-accent-500 text-3xl font-bold opacity-50 tabular-nums">{number}</span>
      <h3 className="text-xl font-bold mt-2 mb-4 tracking-tight">{title}</h3>
      <ul className="space-y-2.5">
        {items.map((item, i) => (
          <li key={i} className="flex items-start space-x-2 text-sm text-navy-300">
            <CheckCircle className="h-4 w-4 text-accent-500 mt-0.5 flex-shrink-0" />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ─── Signed-In Dashboard Home ───

function SignedInHome({ user }) {
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => { loadCompanies(); }, []);

  const loadCompanies = async () => {
    setLoading(true);
    try {
      const res = await getCompanies();
      setCompanies(res.data);
      setError(null);
    } catch (err) {
      console.error('Failed to load companies:', err);
      setError('Failed to load companies. Please try again later.');
    } finally {
      setLoading(false);
    }
  };

  const greeting = new Date().getHours() < 12 ? 'Good morning' : new Date().getHours() < 18 ? 'Good afternoon' : 'Good evening';
  const firstName = user.full_name?.split(' ')[0] || 'there';

  return (
    <div>
      {/* Personalized Header */}
      <section className="bg-navy-950 text-white py-12 px-4 relative overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent-500/40 to-transparent"></div>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          <div className="flex items-center justify-between flex-wrap gap-6">
            <div>
              <p className="text-accent-400 text-sm font-semibold mb-1.5">{greeting}, {firstName}</p>
              <h1 className="text-2xl lg:text-3xl font-bold tracking-tight">Credit Decisioning Overview</h1>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link to="/new-company" className="btn-accent">
                <PlusCircle className="h-4 w-4 mr-2" /><span>New Analysis</span>
              </Link>
              <Link to="/analyzer" className="btn-secondary !bg-white/5 !text-white !border-white/15 hover:!bg-white/10">
                <BarChart3 className="h-4 w-4 mr-2" /><span>Open Analyzer</span>
              </Link>
              {ROLE_HOME[user.role] && user.role !== 'employee' && (
                <Link to={ROLE_HOME[user.role]} className="btn-secondary !bg-white/5 !text-white !border-white/15 hover:!bg-white/10">
                  {user.role === 'manager' ? <ClipboardList className="h-4 w-4 mr-2" /> : <Settings className="h-4 w-4 mr-2" />}
                  <span>{user.role === 'manager' ? 'Approvals' : 'Admin'}</span>
                </Link>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Stats */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 -mt-6 relative z-10">
        {loading ? (
          <div className="flex justify-center py-8"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-navy-900"></div></div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <StatCard icon={<Building2 className="h-4.5 w-4.5" />} label="Total Companies" value={companies.length} color="navy" />
            <StatCard icon={<Clock className="h-4.5 w-4.5" />} label="Pending Analysis" value={companies.filter((c) => !c.loan_amount_requested).length} color="warning" />
            <StatCard icon={<CheckCircle className="h-4.5 w-4.5" />} label="Completed" value={companies.filter((c) => c.loan_amount_requested).length} color="success" />
            <StatCard icon={<TrendingUp className="h-4.5 w-4.5" />} label="Active Reviews" value={companies.length} color="info" />
          </div>
        )}
      </section>

      {/* Recent Companies */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-navy-900">Recent Analyses</h2>
            <p className="text-navy-500 mt-1">Companies under credit evaluation</p>
          </div>
          <Link to="/new-company" className="btn-primary text-sm">
            <Building2 className="h-4 w-4 mr-2" />New Analysis
          </Link>
        </div>

        {error ? (
          <div className="text-center py-12 card rounded-2xl border-danger-200 bg-danger-50">
            <AlertTriangle className="h-12 w-12 text-danger-400 mx-auto mb-3" />
            <h3 className="text-lg font-semibold text-danger-800">{error}</h3>
            <button onClick={loadCompanies} className="btn-secondary text-sm mt-4">Retry</button>
          </div>
        ) : !loading && companies.length === 0 ? (
          <div className="text-center py-20 card rounded-2xl">
            <Building2 className="h-16 w-16 text-navy-200 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-navy-900">No companies yet</h3>
            <p className="text-navy-500 mt-2 mb-6">Start by creating a new credit analysis for an Indian corporate.</p>
            <Link to="/new-company" className="btn-primary"><span>Create First Analysis</span><ArrowRight className="ml-2 h-4 w-4" /></Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {companies.map((company) => <CompanyCard key={company.id} company={company} />)}
          </div>
        )}
      </section>
    </div>
  );
}

function StatCard({ icon, label, value, color }) {
  const iconMap = {
    navy: 'bg-navy-100 text-navy-700',
    warning: 'bg-warning-50 text-warning-600',
    success: 'bg-success-50 text-success-600',
    info: 'bg-accent-50 text-accent-700',
  };
  return (
    <div className="stat-tile">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-[11px] font-bold text-navy-400 uppercase tracking-wider">{label}</p>
          <p className="text-2xl font-bold text-navy-900 mt-1 tabular-nums">{value}</p>
        </div>
        <div className={`p-2 rounded-lg ${iconMap[color]}`}>{icon}</div>
      </div>
    </div>
  );
}

function CompanyCard({ company }) {
  const hasLoan = !!company.loan_amount_requested;
  return (
    <Link to={`/company/${company.id}`} className="card p-6 card-hover block group">
      <div className="flex items-start justify-between">
        <div className="flex items-center space-x-3 min-w-0">
          <div className="p-2 bg-navy-50 rounded-lg flex-shrink-0">
            <Building2 className="h-5 w-5 text-navy-700" />
          </div>
          <div className="min-w-0">
            <h3 className="text-base font-semibold text-navy-900 group-hover:text-accent-700 truncate">{company.name}</h3>
            <p className="text-sm text-navy-500 truncate">{company.industry || 'Industry not specified'}</p>
          </div>
        </div>
        <ArrowRight className="h-4 w-4 text-navy-300 group-hover:text-accent-600 transition flex-shrink-0 mt-1" />
      </div>
      <div className="mt-4 pt-4 border-t border-navy-100 flex items-center justify-between text-sm">
        <span className="font-semibold text-navy-800 tabular-nums">
          {hasLoan ? `₹${Number(company.loan_amount_requested).toLocaleString('en-IN')}` : 'Loan TBD'}
        </span>
        <span className={`badge ${hasLoan ? 'badge-success' : 'badge-warning'}`}>{hasLoan ? 'Assessed' : 'Pending'}</span>
      </div>
    </Link>
  );
}
