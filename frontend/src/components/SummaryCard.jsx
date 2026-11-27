import React, { useState } from 'react';
import { Copy, Check, BookOpen, Layers, Download, Loader2 } from 'lucide-react';
import { getMethodologyColor } from '../utils/formatters';
import { downloadSummaryPdf } from '../services/api';
import ScoreBadges, { MODEL_INFO, SCORE_HELP } from './ScoreBadges';
import SummaryBody, { summaryBlocks } from './SummaryBody';

export default function SummaryCard({ summary, best }) {
  const [copied, setCopied] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState('');

  const info = MODEL_INFO[summary.method] || {};
  const isExtractive = (summary.kind || info.kind || '').toLowerCase() === 'extractive';

  const handleCopy = () => {
    const text = summaryBlocks(summary)
      .map((b) => `${b.title}\n${b.sentences.join(isExtractive ? '\n' : ' ')}`)
      .join('\n\n');
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = async () => {
    setDownloading(true);
    setDownloadError('');
    try {
      await downloadSummaryPdf(summary.paper_id, [summary.method]);
    } catch (err) {
      setDownloadError(err.message || 'Download failed.');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs transition hover:shadow-sm flex flex-col h-full">
      <div className="flex items-start justify-between gap-3 pb-3 border-b border-slate-100">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className={`px-2.5 py-1 text-xs font-bold uppercase rounded-md border ${getMethodologyColor(summary.method)}`}>
              {summary.label || info.label || summary.method}
            </span>
            <span className="text-xs font-medium text-slate-500">{summary.kind || info.kind}</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1 truncate" title={summary.model_name}>
            {summary.model_name}
          </p>
        </div>

        <div className="flex items-center gap-1 shrink-0">
          <button
            onClick={handleCopy}
            className="flex items-center space-x-1 text-xs text-slate-500 hover:text-slate-800 transition p-1.5 rounded-md hover:bg-slate-100"
            title="Copy the whole summary"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
            <span className={copied ? 'text-emerald-600 font-medium' : ''}>{copied ? 'Copied' : 'Copy'}</span>
          </button>
          <button
            onClick={handleDownload}
            disabled={downloading}
            className="flex items-center space-x-1 text-xs text-slate-500 hover:text-rose-700 transition p-1.5 rounded-md hover:bg-rose-50 disabled:opacity-50"
            title="Download this summary as PDF"
          >
            {downloading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            <span>PDF</span>
          </button>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider" title={SCORE_HELP}>
          Overview accuracy
        </span>
        <ScoreBadges scores={summary.scores} best={best} />
      </div>

      {/* Overview + each section, first 150 words then "Show more" */}
      <div className="mt-4 flex-1">
        <SummaryBody summary={summary} />
        {summary.note && <p className="mt-3 text-xs text-amber-700">{summary.note}</p>}
      </div>

      {downloadError && <p className="mt-2 text-xs text-rose-600">{downloadError}</p>}

      <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center gap-4 text-xs text-slate-500">
        <span className="flex items-center gap-1">
          <BookOpen className="w-3.5 h-3.5 text-slate-400" />
          {summary.word_count || 0} words in total
        </span>
        <span className="flex items-center gap-1">
          <Layers className="w-3.5 h-3.5 text-slate-400" />
          {(summary.sections || []).length} sections
        </span>
      </div>
    </div>
  );
}
