import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getCompanies } from '../services/api';
import {
  Building2, ArrowRight, AlertTriangle, CheckCircle,
  Clock, TrendingUp, Shield, BarChart3, FileSearch,
  Brain, Landmark, ChevronRight, Zap, Globe, ShieldCheck, Lock,
} from 'lucide-react';

export default function HomePage() {
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadCompanies();
  }, []);

  const loadCompanies = async () => {
    try {
      const res = await getCompanies();
      setCompanies(res.data);
    } catch (err) {
      console.error('Failed to load companies:', err);
      setError('Failed to load companies. Please try again later.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      {/* Hero Section */}
      <section className="gradient-hero text-white py-20 px-4 relative overflow-hidden">
        {/* Subtle structural accents — no glow orbs */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-accent-500/40 to-transparent"></div>
          <div className="absolute top-0 right-0 w-[36rem] h-[36rem] -mr-48 -mt-48 border border-white/[0.04] rounded-full"></div>
          <div className="absolute top-0 right-0 w-[26rem] h-[26rem] -mr-32 -mt-32 border border-white/[0.04] rounded-full"></div>
        </div>
        <div className="max-w-7xl mx-auto relative">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div>
              <div className="inline-flex items-center space-x-2 bg-white/5 ring-1 ring-white/10 rounded-full px-3.5 py-1.5 mb-6">
                <ShieldCheck className="h-3.5 w-3.5 text-success-500" />
                <span className="text-xs font-semibold tracking-wide text-navy-200 uppercase">Bank-Grade AI Credit Decisioning</span>
              </div>
              <h1 className="text-4xl lg:text-5xl font-bold leading-[1.1] mb-6 tracking-tight">
                Intelligent Corporate
                <span className="block text-accent-400">Credit Analysis</span>
              </h1>
              <p className="text-base text-navy-300 mb-8 leading-relaxed max-w-xl">
                Automate Credit Appraisal Memos (CAM) for Indian mid-sized corporates.
                Multi-source data ingestion, AI research, and ML-driven lending recommendations
                — all compliant with RBI IRAC norms.
              </p>
              <div className="flex flex-wrap gap-3">
                <Link to="/new-company" className="btn-accent">
                  <span>Start New Analysis</span>
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
                <Link to="/analyzer" className="btn-secondary !bg-white/5 !text-white !border-white/15 hover:!bg-white/10">
                  <span>View Dashboard</span>
                  <ChevronRight className="ml-1 h-4 w-4" />
                </Link>
              </div>
              <div className="trust-strip mt-8 !text-navy-400">
                <Lock className="h-3 w-3" />
                <span>Encrypted document handling · Audit-traced AI decisions · RBI IRAC aligned</span>
              </div>
            </div>
            <div className="hidden lg:grid grid-cols-2 gap-3">
              <FeatureCard
                icon={<FileSearch className="h-5 w-5" />}
                title="Data Ingestor"
                desc="OCR + NLP extraction from Indian financial documents"
              />
              <FeatureCard
                icon={<Globe className="h-5 w-5" />}
                title="Research Agent"
                desc="Web-scale intelligence from NCLT, SEBI, MCA sources"
              />
              <FeatureCard
                icon={<Brain className="h-5 w-5" />}
                title="Risk Engine"
                desc="ML ensemble with SHAP explainability"
              />
              <FeatureCard
                icon={<Landmark className="h-5 w-5" />}
                title="Indian Context"
                desc="RBI norms, GST, CIBIL, Ind-AS compliant"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="bg-white border-b border-navy-100 py-6 px-4">
        <div className="max-w-7xl mx-auto">
          {loading ? (
            <div className="flex justify-center py-4">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            </div>
          ) : (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <StatCard
                icon={<Building2 className="h-4.5 w-4.5" />}
                label="Total Companies"
                value={companies.length}
                color="navy"
              />
              <StatCard
                icon={<Clock className="h-4.5 w-4.5" />}
                label="Pending Analysis"
                value={companies.filter((c) => !c.loan_amount_requested).length}
                color="warning"
              />
              <StatCard
                icon={<CheckCircle className="h-4.5 w-4.5" />}
                label="Completed"
                value={companies.filter((c) => c.loan_amount_requested).length}
                color="success"
              />
              <StatCard
                icon={<TrendingUp className="h-4.5 w-4.5" />}
                label="Active Reviews"
                value={companies.length}
                color="info"
              />
            </div>
          )}
        </div>
      </section>

      {/* Recent Companies */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-navy-900">Recent Analyses</h2>
            <p className="text-navy-500 mt-1">Companies under credit evaluation</p>
          </div>
          <Link
            to="/new-company"
            className="btn-primary text-sm"
          >
            <Building2 className="h-4 w-4 mr-2" />
            New Analysis
          </Link>
        </div>

        {error ? (
          <div className="text-center py-12 card rounded-2xl border-red-200 bg-red-50">
            <AlertTriangle className="h-12 w-12 text-red-400 mx-auto mb-3" />
            <h3 className="text-lg font-semibold text-red-800">{error}</h3>
            <button onClick={() => { setError(null); setLoading(true); loadCompanies(); }} className="btn-secondary text-sm mt-4">
              Retry
            </button>
          </div>
        ) : !loading && companies.length === 0 ? (
          <div className="text-center py-20 card rounded-2xl">
            <Building2 className="h-16 w-16 text-navy-200 mx-auto mb-4" />
            <h3 className="text-xl font-semibold text-navy-900">No companies yet</h3>
            <p className="text-navy-500 mt-2 mb-6">
              Start by creating a new credit analysis for an Indian corporate.
            </p>
            <Link to="/new-company" className="btn-primary">
              <span>Create First Analysis</span>
              <ArrowRight className="ml-2 h-4 w-4" />
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {companies.map((company) => (
              <CompanyCard key={company.id} company={company} />
            ))}
          </div>
        )}
      </section>

      {/* Three Pillars Section */}
      <section className="bg-navy-950 text-white py-16 px-4 relative overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/10 to-transparent"></div>
        <div className="max-w-7xl mx-auto text-center mb-12 relative">
          <span className="eyebrow !text-accent-400">Platform Architecture</span>
          <h2 className="text-3xl font-bold mt-2 mb-4 tracking-tight">Three Pillars of Analysis</h2>
          <p className="text-navy-400 max-w-2xl mx-auto text-sm">
            Our platform combines three critical dimensions to deliver comprehensive
            credit assessments for Indian corporates.
          </p>
        </div>
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-8 relative">
          <PillarCard
            number="01"
            title="Data Ingestor"
            items={['PDF/OCR Hindi+English extraction', 'GSTR, CIBIL, ITR parsing', 'Cross-source validation', 'Confidence scoring']}
          />
          <PillarCard
            number="02"
            title="Research Agent"
            items={['CrewAI-powered intelligence', 'NCLT, SEBI, IndianKanoon', 'Promoter background checks', 'Sector & reputation analysis']}
          />
          <PillarCard
            number="03"
            title="Risk Engine"
            items={['Five Cs evaluation', 'ML ensemble (RF/LR/GBT)', 'SHAP explainability', 'RBI IRAC compliance']}
          />
        </div>
      </section>
    </div>
  );
}

function FeatureCard({ icon, title, desc }) {
  return (
    <div className="bg-white/[0.04] rounded-xl p-5 border border-white/[0.08] hover:bg-white/[0.06] hover:border-white/[0.12] transition">
      <div className="text-accent-400 mb-3">{icon}</div>
      <h3 className="font-semibold text-sm mb-1 text-white">{title}</h3>
      <p className="text-navy-400 text-xs leading-relaxed">{desc}</p>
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
    <Link
      to={`/company/${company.id}`}
      className="card p-6 card-hover block group"
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center space-x-3 min-w-0">
          <div className="p-2 bg-navy-50 rounded-lg flex-shrink-0">
            <Building2 className="h-5 w-5 text-navy-700" />
          </div>
          <div className="min-w-0">
            <h3 className="text-base font-semibold text-navy-900 group-hover:text-accent-700 truncate">
              {company.name}
            </h3>
            <p className="text-sm text-navy-500 truncate">
              {company.industry || 'Industry not specified'}
            </p>
          </div>
        </div>
        <ArrowRight className="h-4 w-4 text-navy-300 group-hover:text-accent-600 transition flex-shrink-0 mt-1" />
      </div>
      <div className="mt-4 pt-4 border-t border-navy-100 flex items-center justify-between text-sm">
        <span className="font-semibold text-navy-800 tabular-nums">
          {hasLoan
            ? `₹${Number(company.loan_amount_requested).toLocaleString('en-IN')}`
            : 'Loan TBD'}
        </span>
        <span className={`badge ${hasLoan ? 'badge-success' : 'badge-warning'}`}>
          {hasLoan ? 'Assessed' : 'Pending'}
        </span>
      </div>
    </Link>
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
