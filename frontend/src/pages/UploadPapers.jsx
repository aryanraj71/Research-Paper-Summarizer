import React, { useState, useEffect } from 'react';
import { RefreshCw, FileText, CheckSquare, Square, Trash2, ArrowRight } from 'lucide-react';
import FileUploader from '../components/FileUploader';
import PaperCard from '../components/PaperCard';
import LoadingIndicator from '../components/LoadingIndicator';
import { getPapers, deletePaper } from '../services/api';

export default function UploadPapers({ setActiveTab, setSelectedPaperForSummary }) {
  const [papers, setPapers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedPaperIds, setSelectedPaperIds] = useState([]);
  const [feedback, setFeedback] = useState('');

  useEffect(() => {
    loadPapers();
  }, []);

  // Text extraction runs in the background after upload, so keep refreshing
  // quietly until no paper is still being processed.
  useEffect(() => {
    const pending = papers.some((p) => p.status === 'uploaded' || p.status === 'processing');
    if (!pending) return undefined;
    const timer = setTimeout(async () => {
      try {
        setPapers(await getPapers());
      } catch (err) {
        console.error('Failed to refresh papers:', err);
      }
    }, 3000);
    return () => clearTimeout(timer);
  }, [papers]);

  const loadPapers = async () => {
    try {
      setLoading(true);
      const data = await getPapers();
      setPapers(data);
    } catch (err) {
      console.error('Failed to load papers:', err);
      setFeedback('Failed to fetch uploaded papers.');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (paperId) => {
    if (!window.confirm('Are you sure you want to delete this research paper?')) return;
    try {
      await deletePaper(paperId);
      setPapers((prev) => prev.filter((p) => p.id !== paperId));
      setSelectedPaperIds((prev) => prev.filter((id) => id !== paperId));
    } catch (err) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const handleToggleSelect = (paperId) => {
    setSelectedPaperIds((prev) =>
      prev.includes(paperId) ? prev.filter((id) => id !== paperId) : [...prev, paperId]
    );
  };

  const handleSelectAll = () => {
    if (selectedPaperIds.length === papers.length) {
      setSelectedPaperIds([]);
    } else {
      setSelectedPaperIds(papers.map((p) => p.id));
    }
  };

  const handleGoToSummarize = (paper) => {
    if (setSelectedPaperForSummary) {
      setSelectedPaperForSummary(paper);
    }
    setActiveTab('summaries');
  };

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            Research Paper Upload & Library
          </h2>
          <p className="text-sm text-slate-500">
            Upload PDF research papers to extract text, structured sections, and metadata.
          </p>
        </div>
        <button
          onClick={loadPapers}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-600 bg-white hover:bg-slate-50 border border-slate-200 rounded-lg shadow-xs transition self-start"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh List</span>
        </button>
      </div>

      {/* Upload Component */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs">
        <h3 className="text-sm font-semibold text-slate-800 mb-3 flex items-center gap-2">
          <FileText className="w-4 h-4 text-blue-600" />
          <span>Upload Multiple Academic PDFs</span>
        </h3>
        <FileUploader onUploadComplete={() => loadPapers()} />
      </div>

      {/* Uploaded Papers Library */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <h3 className="font-semibold text-slate-900 text-base">
              Paper Repository ({papers.length})
            </h3>
            {papers.length > 0 && (
              <button
                onClick={handleSelectAll}
                className="text-xs font-medium text-blue-600 hover:text-blue-800 flex items-center gap-1"
              >
                {selectedPaperIds.length === papers.length ? (
                  <>
                    <CheckSquare className="w-3.5 h-3.5" />
                    <span>Deselect All</span>
                  </>
                ) : (
                  <>
                    <Square className="w-3.5 h-3.5" />
                    <span>Select All</span>
                  </>
                )}
              </button>
            )}
          </div>

          {selectedPaperIds.length >= 2 && (
            <button
              onClick={() => setActiveTab('comparison')}
              className="flex items-center gap-2 px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-xs transition"
            >
              <span>Compare Selected ({selectedPaperIds.length})</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {loading ? (
          <LoadingIndicator message="Fetching uploaded research papers..." />
        ) : papers.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-12 text-center text-slate-500">
            <FileText className="w-12 h-12 text-slate-300 mx-auto mb-3" />
            <h4 className="font-semibold text-slate-700 text-sm">No research papers in library</h4>
            <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
              Drag and drop PDF papers above or upload sample papers from the <code>sample_papers/</code> folder.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {papers.map((paper) => (
              <PaperCard
                key={paper.id}
                paper={paper}
                onDelete={handleDelete}
                onSelect={handleToggleSelect}
                isSelected={selectedPaperIds.includes(paper.id)}
                onSummarize={handleGoToSummarize}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
