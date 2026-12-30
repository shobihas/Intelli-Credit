import React from 'react';
import {
  Shield, FileSearch, Globe, Brain, Landmark, CheckCircle,
  BarChart3, Lock, Cpu, Database, Layers, ArrowRight,
} from 'lucide-react';
import { Link } from 'react-router-dom';

export default function AboutPage() {
  return (
    <div>
      {/* Hero */}
      <section className="gradient-hero text-white py-16 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <h1 className="text-4xl font-bold mb-4">About Intelli-Credit</h1>
          <p className="text-lg text-navy-200 max-w-2xl mx-auto leading-relaxed">
            An AI-assisted corporate credit appraisal project built for Indian mid-sized corporates.
            It drafts Credit Appraisal Memos by combining uploaded documents,
            web search, and ML-based lending recommendations.
          </p>
        </div>
      </section>

      {/* Mission */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-blue-600 mb-2 block">Our Mission</span>
            <h2 className="text-3xl font-bold text-navy-900 mb-4">
              Making Corporate Credit Assessment Easier to Explain
            </h2>
            <p className="text-navy-600 leading-relaxed mb-6">
              Traditional credit appraisal for Indian mid-sized corporates takes a lot
              of manual work. Intelli-Credit uses AI to read financial documents, search the web
              for news, court cases and regulatory actions, and produce a risk score with its
              reasons. The scoring model is trained on synthetic data, so it is a demonstration
              and not a tool for real lending decisions.
            </p>
            <div className="space-y-3">
              {[
                'Flags SMA/NPA status stated in uploaded documents',
                'Hindi + English OCR for scanned pages',
                'Reads CIBIL scores from uploaded reports',
                'Compares GSTR-2A and 3B tax credit figures',
                'SHAP reasons for every risk score',
              ].map((item, i) => (
                <div key={i} className="flex items-center space-x-3">
                  <CheckCircle className="h-5 w-5 text-emerald-500 flex-shrink-0" />
                  <span className="text-navy-700 text-sm font-medium">{item}</span>
                </div>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <InfoCard icon={<FileSearch />} title="Data Ingestor" desc="PyMuPDF for PDFs, with PaddleOCR for scanned pages" />
            <InfoCard icon={<Globe />} title="Research Agent" desc="Web search for NCLT, SEBI, MCA and court results, summarised with LangChain" />
            <InfoCard icon={<Brain />} title="ML Engine" desc="Best of three scikit-learn models (RF/LR/GBT) with SHAP explainability" />
            <InfoCard icon={<Landmark />} title="CAM Generator" desc="Credit Appraisal Memo in Word format with Five Cs reasoning" />
          </div>
        </div>
      </section>

      {/* Tech Stack */}
      <section className="bg-navy-900 text-white py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold mb-4">Technology Stack</h2>
            <p className="text-navy-300 max-w-xl mx-auto">
              The main tools and frameworks used
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <TechCard icon={<Cpu />} category="Backend" items={['FastAPI', 'SQLAlchemy', 'PostgreSQL', 'Docker']} />
            <TechCard icon={<Layers />} category="Frontend" items={['React 18', 'Vite', 'Tailwind CSS', 'Recharts']} />
            <TechCard icon={<Brain />} category="AI/ML" items={['GPT-OSS 120B via Groq', 'LangChain', 'LangGraph', 'scikit-learn']} />
            <TechCard icon={<Database />} category="Processing" items={['PyMuPDF', 'PaddleOCR', 'SHAP', 'python-docx']} />
          </div>
        </div>
      </section>

      {/* Indian Context */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-navy-900 mb-4">Built for Indian Documents</h2>
          <p className="text-navy-500 max-w-2xl mx-auto">
            What the app looks for in uploaded documents and web search results.
            It does not check legal or regulatory compliance.
          </p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <ContextCard
            title="Regulatory Signals"
            items={['SMA-0/1/2 and NPA status in documents', 'Web search for SEBI orders and RBI penalties', 'Web search for MCA/ROC defaults', 'Web search for NCLT and court cases']}
          />
          <ContextCard
            title="Financial Standards"
            items={['Reads Ind-AS format statements', 'Converts every amount to ₹ lakhs', 'Uses the latest financial year', 'Ratio checks based on Tandon Committee norms']}
          />
          <ContextCard
            title="Tax & GST"
            items={['GSTR-2A/2B vs 3B tax credit comparison', 'GST turnover vs reported revenue', 'Web search for GST notices and DGGI cases']}
          />
        </div>
      </section>

      {/* CTA */}
      <section className="bg-navy-50 border-t border-navy-100 py-12 px-4">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-2xl font-bold text-navy-900 mb-4">Ready to Start?</h2>
          <p className="text-navy-600 mb-6">
            Add a company and upload its documents.
          </p>
          <Link to="/new-company" className="btn-primary">
            <span>Start New Analysis</span>
            <ArrowRight className="ml-2 h-4 w-4" />
          </Link>
        </div>
      </section>
    </div>
  );
}

function InfoCard({ icon, title, desc }) {
  return (
    <div className="card p-6 hover:shadow-md transition">
      <div className="text-navy-600 mb-3">{icon}</div>
      <h3 className="font-semibold text-navy-900 mb-1">{title}</h3>
      <p className="text-sm text-navy-500 leading-relaxed">{desc}</p>
    </div>
  );
}

function TechCard({ icon, category, items }) {
  return (
    <div className="bg-navy-800/50 rounded-xl p-6 border border-navy-700/30">
      <div className="text-blue-400 mb-3">{icon}</div>
      <h3 className="font-bold text-lg mb-3">{category}</h3>
      <ul className="space-y-2">
        {items.map((item, i) => (
          <li key={i} className="text-sm text-navy-300 flex items-center space-x-2">
            <div className="h-1.5 w-1.5 rounded-full bg-blue-400"></div>
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function ContextCard({ title, items }) {
  return (
    <div className="card p-6">
      <h3 className="font-bold text-navy-900 mb-4 text-lg">{title}</h3>
      <ul className="space-y-3">
        {items.map((item, i) => (
          <li key={i} className="flex items-start space-x-2 text-sm">
            <CheckCircle className="h-4 w-4 text-emerald-500 mt-0.5 flex-shrink-0" />
            <span className="text-navy-600">{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
