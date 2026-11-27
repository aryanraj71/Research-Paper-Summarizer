import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  GitBranch, 
  HelpCircle, 
  Compass, 
  Layers, 
  Play, 
  CheckSquare, 
  Square, 
  AlertCircle 
} from 'lucide-react';
import { getPapers, comparePapers } from '../services/api';
import LoadingIndicator from '../components/LoadingIndicator';

export default function ResearchGaps() {
  const [papers, setPapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [loading, setLoading] = useState(false);
  const [gapData, setGapData] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    loadPapers();
  }, []);

  const loadPapers = async () => {
    try {
      const data = await getPapers();
      setPapers(data);
      if (data.length >= 2) {
        setSelectedIds(data.map((p) => p.id));
      }
    } catch (err) {
      console.error('Failed to load papers:', err);
    }
  };

  const handleToggleSelect = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  const handleAnalyzeGaps = async () => {
    if (selectedIds.length < 2) {
      setErrorMsg('Please select at least 2 papers for research gap identification.');
      return;
    }
    setLoading(true);
    setErrorMsg('');

    try {
      const result = await comparePapers(selectedIds, true);
      setGapData(result.research_gaps || []);
    } catch (err) {
      setErrorMsg(err.message || 'Research gap analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const getCategoryIcon = (category) => {
    switch (category?.toLowerCase()) {
      case 'limitation':
        return <AlertTriangle className="w-4 h-4 text-amber-500" />;
      case 'methodology':
        return <GitBranch className="w-4 h-4 text-blue-500" />;
      case 'contradiction':
        return <HelpCircle className="w-4 h-4 text-rose-500" />;
      case 'future_work':
        return <Compass className="w-4 h-4 text-emerald-500" />;
      default:
        return <HelpCircle className="w-4 h-4 text-indigo-500" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          Research Gap & Limitation Identification
        </h2>
        <p className="text-sm text-slate-500">
          Synthesizes recurring limitations, contradictory outcomes, and underexplored areas strictly qualified to uploaded papers.
        </p>
      </div>

      {/* Paper selection & analysis trigger */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-slate-100">
          <h3 className="font-semibold text-slate-800 text-sm flex items-center gap-2">
            <Layers className="w-4 h-4 text-blue-600" />
            <span>Select Papers for Gap Analysis ({selectedIds.length} selected)</span>
          </h3>
          <button
            onClick={handleAnalyzeGaps}
            disabled={loading || selectedIds.length < 2}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold text-xs shadow-xs transition disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>{loading ? 'Analyzing...' : 'Identify Gaps'}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {papers.map((paper) => {
            const isSelected = selectedIds.includes(paper.id);
            return (
              <div
                key={paper.id}
                onClick={() => handleToggleSelect(paper.id)}
                className={`p-3 rounded-xl border cursor-pointer transition ${
                  isSelected
                    ? 'border-blue-600 bg-blue-50/60 shadow-xs'
                    : 'border-slate-200 hover:border-slate-300 bg-white'
                }`}
              >
                <div className="flex items-start gap-2">
                  <div className="pt-0.5">
                    {isSelected ? (
                      <CheckSquare className="w-4 h-4 text-blue-600 shrink-0" />
                    ) : (
                      <Square className="w-4 h-4 text-slate-400 shrink-0" />
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-semibold text-slate-900 truncate" title={paper.title}>
                      {paper.title || paper.filename}
                    </p>
                    <p className="text-[11px] text-slate-500 truncate mt-0.5">
                      {paper.authors || 'Authors N/A'}
                    </p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {errorMsg && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {/* Loading */}
      {loading && (
        <LoadingIndicator
          message="Scanning limitation sections and synthesizing research gaps..."
          subtext="Correlating stated constraints, evaluation caveats, and future recommendations across papers."
        />
      )}

      {/* Academic Disclaimer Notice */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-xs text-amber-800 flex items-start gap-3">
        <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold">Academic Qualification Notice: </span>
          All identified gaps represent <span className="font-semibold italic">"potential research gaps within the uploaded papers"</span> and do not assert global unexploration across the broader academic literature.
        </div>
      </div>

      {/* Gaps List */}
      {gapData && (
        <div className="space-y-4">
          <h3 className="font-semibold text-slate-900 text-base">
            Identified Research Gaps & Stated Constraints ({gapData.length})
          </h3>

          {gapData.length === 0 ? (
            <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-slate-400 text-sm">
              No prominent cross-paper research gaps detected among the selected papers.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {gapData.map((gap, i) => (
                <div
                  key={i}
                  className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs space-y-3"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <span className="p-1.5 rounded-lg bg-slate-100 shrink-0">
                        {getCategoryIcon(gap.category)}
                      </span>
                      <h4 className="font-bold text-slate-900 text-sm">{gap.title}</h4>
                    </div>
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-100 text-slate-600 shrink-0">
                      {gap.category || 'Gap'}
                    </span>
                  </div>

                  <p className="text-xs text-slate-600 leading-relaxed">
                    {gap.description}
                  </p>

                  {gap.supporting_papers && gap.supporting_papers.length > 0 && (
                    <div className="pt-2 border-t border-slate-100">
                      <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-1">
                        Evidenced in Papers:
                      </p>
                      <div className="flex flex-wrap gap-1">
                        {gap.supporting_papers.map((pTitle, pIdx) => (
                          <span
                            key={pIdx}
                            className="text-[11px] bg-blue-50 text-blue-700 px-2 py-0.5 rounded border border-blue-100 font-medium truncate max-w-xs"
                            title={pTitle}
                          >
                            {pTitle}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {gap.suggested_direction && (
                    <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs text-slate-700">
                      <span className="font-semibold text-slate-800">Future Direction: </span>
                      {gap.suggested_direction}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
