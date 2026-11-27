import React, { useState, useEffect } from 'react';
import { 
  FileText, 
  Sparkles, 
  GitCompare, 
  Download, 
  ArrowRight, 
  Clock, 
  Layers,
  UploadCloud 
} from 'lucide-react';
import { getDashboardStats } from '../services/api';
import LoadingIndicator from '../components/LoadingIndicator';
import { formatDate } from '../utils/formatters';

export default function Dashboard({ setActiveTab }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      setLoading(true);
      const data = await getDashboardStats();
      setStats(data);
    } catch (err) {
      console.error('Error fetching dashboard stats:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <LoadingIndicator message="Loading dashboard statistics..." />;
  }

  const statCards = [
    {
      title: 'Uploaded Papers',
      value: stats?.total_papers || 0,
      subtext: `${stats?.processed_papers || 0} extracted`,
      icon: FileText,
      color: 'bg-blue-50 text-blue-600',
    },
    {
      title: 'Summaries Generated',
      value: stats?.total_summaries || 0,
      subtext: 'TF-IDF, TextRank, BART, T5',
      icon: Sparkles,
      color: 'bg-purple-50 text-purple-600',
    },
    {
      title: 'Comparisons Run',
      value: stats?.total_comparisons || 0,
      subtext: 'Sentence-BERT embeddings',
      icon: GitCompare,
      color: 'bg-indigo-50 text-indigo-600',
    },
    {
      title: 'Reports Exported',
      value: stats?.total_reports || 0,
      subtext: 'PDF & DOCX formats',
      icon: Download,
      color: 'bg-emerald-50 text-emerald-600',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Hero Welcome */}
      <div className="bg-gradient-to-r from-blue-700 via-blue-600 to-indigo-700 rounded-2xl p-6 sm:p-8 text-white shadow-md">
        <div className="max-w-2xl">
          <span className="inline-block bg-white/20 backdrop-blur-xs text-xs font-semibold px-2.5 py-1 rounded-full mb-3">
            Academic Research Intelligence
          </span>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
            Research Paper Summarizer & Report Generator
          </h1>
          <p className="mt-2 text-sm sm:text-base text-blue-100 leading-relaxed">
            Upload multiple academic PDF papers to extract structured sections, generate traditional NLP and deep learning summaries, perform semantic cross-paper comparisons, and export formatted reports.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <button
              onClick={() => setActiveTab('upload')}
              className="flex items-center gap-2 px-4 py-2 bg-white text-blue-700 hover:bg-blue-50 font-semibold text-xs sm:text-sm rounded-lg shadow-xs transition"
            >
              <UploadCloud className="w-4 h-4" />
              <span>Upload New Papers</span>
            </button>
            <button
              onClick={() => setActiveTab('comparison')}
              className="flex items-center gap-2 px-4 py-2 bg-blue-800/60 hover:bg-blue-800 text-white font-semibold text-xs sm:text-sm rounded-lg border border-white/20 transition"
            >
              <GitCompare className="w-4 h-4" />
              <span>Compare Papers</span>
            </button>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card, i) => {
          const Icon = card.icon;
          return (
            <div key={i} className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  {card.title}
                </span>
                <div className={`p-2 rounded-lg ${card.color}`}>
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-3">
                <span className="text-2xl font-bold text-slate-900">{card.value}</span>
                <p className="text-xs text-slate-400 mt-1">{card.subtext}</p>
              </div>
            </div>
          );
        })}
      </div>

      {/* Recent Papers & Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Papers */}
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <h3 className="font-semibold text-slate-800 text-sm flex items-center gap-2">
              <Layers className="w-4 h-4 text-blue-600" />
              <span>Recently Uploaded Papers</span>
            </h3>
            <button
              onClick={() => setActiveTab('upload')}
              className="text-xs font-semibold text-blue-600 hover:text-blue-800 flex items-center gap-1"
            >
              <span>View all</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="mt-3 divide-y divide-slate-100">
            {stats?.recent_papers && stats.recent_papers.length > 0 ? (
              stats.recent_papers.map((p) => (
                <div key={p.id} className="py-3 flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-slate-900 truncate" title={p.title}>
                      {p.title || p.filename}
                    </p>
                    <p className="text-xs text-slate-500 truncate mt-0.5">
                      {p.authors || 'Authors N/A'} {p.year ? `· ${p.year}` : ''}
                    </p>
                  </div>
                  <span className="text-xs text-slate-400 shrink-0 flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {formatDate(p.created_at)}
                  </span>
                </div>
              ))
            ) : (
              <div className="py-8 text-center text-slate-400 text-sm">
                No papers uploaded yet. Upload sample papers to explore the pipeline.
              </div>
            )}
          </div>
        </div>

        {/* NLP Pipeline Highlights */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs flex flex-col justify-between">
          <div>
            <h3 className="font-semibold text-slate-800 text-sm mb-3">
              NLP Architecture Stack
            </h3>
            <div className="space-y-3 text-xs text-slate-600">
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100">
                <span className="font-semibold text-slate-800 block mb-0.5">
                  1. Traditional Extractive NLP
                </span>
                TF-IDF frequency scoring & TextRank sentence graph with PageRank.
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100">
                <span className="font-semibold text-slate-800 block mb-0.5">
                  2. Deep Learning Transformers
                </span>
                Abstractive summarization via Hugging Face BART & T5 with chunking.
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100">
                <span className="font-semibold text-slate-800 block mb-0.5">
                  3. Semantic BERT & Gaps
                </span>
                all-MiniLM-L6-v2 cosine matrix, KMeans clustering, and gap analysis.
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 text-center">
            <span className="text-[11px] text-slate-400 font-mono">
              PyMuPDF · Scikit-Learn · ReportLab
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
