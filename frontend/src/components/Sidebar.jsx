import React from 'react';
import { 
  LayoutDashboard, 
  UploadCloud, 
  FileText, 
  GitCompare, 
  HelpCircle,
  Download,
  Columns
} from 'lucide-react';

const navItems = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'upload', label: 'Upload Papers', icon: UploadCloud },
  { id: 'summaries', label: 'Summaries', icon: FileText },
  { id: 'summary-compare', label: 'Compare Summaries', icon: Columns },
  { id: 'comparison', label: 'Paper Comparison', icon: GitCompare },
  { id: 'gaps', label: 'Research Gaps', icon: HelpCircle },
  { id: 'reports', label: 'Reports', icon: Download },
];

export default function Sidebar({ activeTab, setActiveTab }) {
  return (
    <aside className="w-64 bg-white border-r border-slate-200 min-h-[calc(100vh-4rem)] p-4 flex flex-col justify-between">
      <div className="space-y-1">
        <p className="px-3 text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
          Workspace Navigation
        </p>
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center space-x-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-blue-50 text-blue-700 font-semibold'
                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Icon className={`w-4 h-4 ${isActive ? 'text-blue-600' : 'text-slate-400'}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </div>

      <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80 text-xs text-slate-500">
        <p className="font-semibold text-slate-700 mb-1">Academic NLP Project</p>
        <p>Combining TF-IDF, TextRank, Hugging Face Transformers & Sentence-BERT.</p>
      </div>
    </aside>
  );
}
