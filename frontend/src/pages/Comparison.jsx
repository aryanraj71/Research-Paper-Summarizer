import React, { useState, useEffect } from 'react';
import { 
  GitCompare, 
  Layers, 
  Sparkles, 
  Play, 
  CheckSquare, 
  Square, 
  AlertCircle,
  FileDown 
} from 'lucide-react';
import { getPapers, comparePapers } from '../services/api';
import ComparisonTable from '../components/ComparisonTable';
import SimilarityChart from '../components/SimilarityChart';
import LoadingIndicator from '../components/LoadingIndicator';

export default function Comparison({ setActiveTab, setComparisonForReport }) {
  const [papers, setPapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [useLlm, setUseLlm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [comparisonResult, setComparisonResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    loadPapers();
  }, []);

  const loadPapers = async () => {
    try {
      const data = await getPapers();
      setPapers(data);
      // Auto-select first 2-3 papers if available
      if (data.length >= 2 && selectedIds.length === 0) {
        setSelectedIds(data.slice(0, 3).map((p) => p.id));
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

  const handleRunComparison = async () => {
    if (selectedIds.length < 2) {
      setErrorMsg('Please select at least 2 papers for comparative analysis.');
      return;
    }
    setLoading(true);
    setErrorMsg('');

    try {
      const result = await comparePapers(selectedIds, useLlm);
      setComparisonResult(result);
      if (setComparisonForReport) {
        setComparisonForReport(result);
      }
    } catch (err) {
      setErrorMsg(err.message || 'Paper comparison failed.');
    } finally {
      setLoading(false);
    }
  };

  const selectedPapersList = papers.filter((p) => selectedIds.includes(p.id));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            Multi-Paper Comparative Analysis & Semantic Matrix
          </h2>
          <p className="text-sm text-slate-500">
            Compare across 9 academic dimensions and evaluate Sentence-BERT semantic similarity.
          </p>
        </div>

        {comparisonResult && (
          <button
            onClick={() => setActiveTab('reports')}
            className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-xs transition self-start"
          >
            <FileDown className="w-4 h-4" />
            <span>Generate Report from this Comparison</span>
          </button>
        )}
      </div>

      {/* Paper Selection Card */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-slate-100">
          <h3 className="font-semibold text-slate-800 text-sm flex items-center gap-2">
            <Layers className="w-4 h-4 text-blue-600" />
            <span>Select Papers for Review ({selectedIds.length} selected)</span>
          </h3>
          <span className="text-xs text-slate-500">
            Minimum 2 papers required
          </span>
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

        {/* Options & Action */}
        <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-4">
          <label className="flex items-center space-x-2 text-xs text-slate-700 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={useLlm}
              onChange={(e) => setUseLlm(e.target.checked)}
              className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500"
            />
            <span className="flex items-center gap-1">
              <Sparkles className="w-3.5 h-3.5 text-amber-500" />
              <span>Enable Generative AI synthesis (Gemini/Groq or local fallback)</span>
            </span>
          </label>

          <button
            onClick={handleRunComparison}
            disabled={loading || selectedIds.length < 2}
            className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold text-sm shadow-xs transition disabled:opacity-50"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{loading ? 'Analyzing Embeddings...' : `Compare ${selectedIds.length} Papers`}</span>
          </button>
        </div>

        {errorMsg && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {/* Loading state */}
      {loading && (
        <LoadingIndicator
          message="Calculating Sentence-BERT cosine embeddings and clustering..."
          subtext="Encoding document vectors, running K-Means partitioning, and synthesizing 9-dimensional comparison matrix."
        />
      )}

      {/* Results Section */}
      {comparisonResult && (
        <div className="space-y-6">
          {/* Similarity Chart & Clusters */}
          <SimilarityChart
            matrix={comparisonResult.similarity_matrix}
            paperTitles={comparisonResult.paper_titles}
            clusters={comparisonResult.clusters}
          />

          {/* 9-Dimensional Comparison Table */}
          <ComparisonTable
            papers={comparisonResult.paper_ids
              .map((id) => papers.find((p) => p.id === id))
              .filter(Boolean)}
            comparisonData={comparisonResult.structured_table}
          />
        </div>
      )}
    </div>
  );
}
