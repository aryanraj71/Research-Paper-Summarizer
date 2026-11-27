import React, { useState, useEffect } from 'react';
import { 
  Download, 
  FileText, 
  FileDown, 
  RefreshCw, 
  Calendar, 
  CheckCircle2, 
  AlertCircle,
  FileCheck 
} from 'lucide-react';
import { 
  getPapers, 
  getReports, 
  generateReport, 
  comparePapers,
  getDownloadUrl 
} from '../services/api';
import LoadingIndicator from '../components/LoadingIndicator';
import { formatDate } from '../utils/formatters';

export default function Reports({ comparisonForReport }) {
  const [papers, setPapers] = useState([]);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(false);
  const [reportsLoading, setReportsLoading] = useState(true);
  const [reportTitle, setReportTitle] = useState('Comprehensive Academic Literature Review');
  const [authorName, setAuthorName] = useState('NLP Project Research Team');
  const [executiveSummary, setExecutiveSummary] = useState(
    'This report synthesizes comparative findings, methodology architectures, and identified research gaps across the analyzed research papers.'
  );
  const [selectedPaperIds, setSelectedPaperIds] = useState([]);
  const [includeComparison, setIncludeComparison] = useState(true);
  const [includeGaps, setIncludeGaps] = useState(true);
  const [feedback, setFeedback] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      setReportsLoading(true);
      const [papersData, reportsData] = await Promise.all([getPapers(), getReports()]);
      setPapers(papersData);
      setReports(reportsData);
      if (papersData.length > 0) {
        setSelectedPaperIds(papersData.map((p) => p.id));
      }
    } catch (err) {
      console.error('Failed to load initial data:', err);
    } finally {
      setReportsLoading(false);
    }
  };

  // Reports are built in the background, so keep refreshing the list until
  // none of them is still pending.
  useEffect(() => {
    const pending = reports.some((r) => r.status === 'pending' || r.status === 'generating');
    if (!pending) return undefined;
    const timer = setTimeout(() => loadReportsList(), 2500);
    return () => clearTimeout(timer);
  }, [reports]);

  const loadReportsList = async () => {
    try {
      const data = await getReports();
      setReports(data);
    } catch (err) {
      console.error('Failed to load reports:', err);
    }
  };

  const handleToggleSelect = (id) => {
    setSelectedPaperIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  const handleGenerateReport = async (e) => {
    e.preventDefault();
    if (selectedPaperIds.length < 2) {
      setErrorMsg('Please select at least 2 research papers: a report is built from a comparison of papers.');
      return;
    }
    setLoading(true);
    setErrorMsg('');
    setFeedback('');

    try {
      // A report is built from a saved comparison. Reuse the one just run on
      // the Comparison page if it covers the same papers; otherwise run one now.
      const sameSelection =
        comparisonForReport?.comparison_id &&
        comparisonForReport.paper_ids?.length === selectedPaperIds.length &&
        comparisonForReport.paper_ids.every((id) => selectedPaperIds.includes(id));
      const comparison = sameSelection ? comparisonForReport : await comparePapers(selectedPaperIds);

      const payload = {
        comparison_id: comparison.comparison_id,
        title: reportTitle,
        author: authorName,
        executive_summary: executiveSummary,
        include_comparison: includeComparison,
        include_gaps: includeGaps,
      };

      await generateReport(payload);
      setFeedback('Report queued. It appears below and the download buttons unlock when it is ready.');
      await loadReportsList();
    } catch (err) {
      setErrorMsg(err.message || 'Report generation failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          Research Report Generation & Export
        </h2>
        <p className="text-sm text-slate-500">
          Synthesize multi-paper summaries, 9-dimensional comparisons, and research gaps into academic PDF & DOCX reports.
        </p>
      </div>

      {/* Report Generator Form */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-5">
        <h3 className="font-semibold text-slate-800 text-sm flex items-center gap-2 pb-3 border-b border-slate-100">
          <FileText className="w-4 h-4 text-blue-600" />
          <span>Configure Research Report</span>
        </h3>

        <form onSubmit={handleGenerateReport} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Report Title
              </label>
              <input
                type="text"
                value={reportTitle}
                onChange={(e) => setReportTitle(e.target.value)}
                required
                className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:outline-hidden"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Prepared By (Author / Team)
              </label>
              <input
                type="text"
                value={authorName}
                onChange={(e) => setAuthorName(e.target.value)}
                required
                className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:outline-hidden"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Executive Summary / Overview Statement
            </label>
            <textarea
              rows="3"
              value={executiveSummary}
              onChange={(e) => setExecutiveSummary(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-lg p-3 focus:ring-2 focus:ring-blue-500 focus:outline-hidden"
            />
          </div>

          {/* Paper Inclusion Checkboxes */}
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
              Include Papers ({selectedPaperIds.length} of {papers.length} selected):
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-48 overflow-y-auto p-2 bg-slate-50 border border-slate-200 rounded-xl">
              {papers.map((p) => (
                <label
                  key={p.id}
                  className="flex items-center space-x-2 text-xs text-slate-700 p-1.5 rounded hover:bg-white cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={selectedPaperIds.includes(p.id)}
                    onChange={() => handleToggleSelect(p.id)}
                    className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500"
                  />
                  <span className="truncate" title={p.title || p.filename}>
                    {p.title || p.filename}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Section Options */}
          <div className="flex flex-wrap items-center gap-6 pt-2">
            <label className="flex items-center space-x-2 text-xs text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={includeComparison}
                onChange={(e) => setIncludeComparison(e.target.checked)}
                className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500"
              />
              <span>Include 9-Dimensional Comparison Matrix</span>
            </label>
            <label className="flex items-center space-x-2 text-xs text-slate-700 cursor-pointer">
              <input
                type="checkbox"
                checked={includeGaps}
                onChange={(e) => setIncludeGaps(e.target.checked)}
                className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500"
              />
              <span>Include Research Gaps & Limitations Section</span>
            </label>
          </div>

          {/* Submission */}
          <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-400">
              Generates publication-quality PDF via ReportLab & editable DOCX via python-docx.
            </span>
            <button
              type="submit"
              disabled={loading || selectedPaperIds.length < 2}
              className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold text-sm shadow-xs transition disabled:opacity-50"
            >
              <FileDown className="w-4 h-4" />
              <span>{loading ? 'Building Report...' : 'Generate Research Report'}</span>
            </button>
          </div>
        </form>

        {feedback && (
          <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg flex items-center gap-2 text-sm">
            <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600" />
            <span>{feedback}</span>
          </div>
        )}

        {errorMsg && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {/* Generated Reports Repository */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-slate-900 text-base">
            Generated Reports Archive ({reports.length})
          </h3>
          <button
            onClick={loadReportsList}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-slate-600 bg-white hover:bg-slate-50 border border-slate-200 rounded-lg shadow-xs transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Refresh</span>
          </button>
        </div>

        {reportsLoading ? (
          <LoadingIndicator message="Fetching reports archive..." />
        ) : reports.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-slate-400 text-sm">
            No reports generated yet. Fill out the form above to build a report.
          </div>
        ) : (
          <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs divide-y divide-slate-100">
            {reports.map((report) => (
              <div key={report.id} className="p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <FileCheck className="w-4 h-4 text-emerald-600 shrink-0" />
                    <h4 className="font-bold text-slate-900 text-sm truncate" title={report.title}>
                      {report.title}
                    </h4>
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                      {report.status || 'ready'}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500 mt-1.5">
                    <span>Includes: {report.paper_count || 0} papers</span>
                    <span className="flex items-center gap-1 text-slate-400">
                      <Calendar className="w-3 h-3" />
                      {formatDate(report.created_at)}
                    </span>
                  </div>
                </div>

                {/* Download Actions */}
                {report.status === 'completed' ? (
                  <div className="flex items-center gap-2 shrink-0">
                    {report.has_pdf && (
                      <a
                        href={getDownloadUrl(report.id, 'pdf')}
                        download
                        className="flex items-center gap-1.5 px-3.5 py-2 bg-rose-50 hover:bg-rose-100 text-rose-700 font-semibold text-xs rounded-lg border border-rose-200 transition"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>Download PDF</span>
                      </a>
                    )}
                    {report.has_docx && (
                      <a
                        href={getDownloadUrl(report.id, 'docx')}
                        download
                        className="flex items-center gap-1.5 px-3.5 py-2 bg-blue-50 hover:bg-blue-100 text-blue-700 font-semibold text-xs rounded-lg border border-blue-200 transition"
                      >
                        <Download className="w-3.5 h-3.5" />
                        <span>Download DOCX</span>
                      </a>
                    )}
                  </div>
                ) : (
                  <span className="text-xs text-slate-500 shrink-0">
                    {report.status === 'failed' ? 'Generation failed' : 'Generating…'}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
