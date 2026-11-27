import React from 'react';
import { FileText, Calendar, Users, Layers, Trash2, ArrowRight } from 'lucide-react';
import { formatFileSize, truncateText } from '../utils/formatters';

export default function PaperCard({ paper, onDelete, onSelect, isSelected = false, onSummarize }) {
  const sections = Array.isArray(paper.sections) ? paper.sections : [];
  const abstract = paper.abstract_ || paper.abstract;
  const isProcessing = paper.status === 'uploaded' || paper.status === 'processing';
  const isFailed = paper.status === 'failed';

  return (
    <div
      className={`bg-white border rounded-xl p-5 shadow-xs transition-all hover:shadow-md ${
        isSelected ? 'border-blue-500 ring-2 ring-blue-100' : 'border-slate-200'
      }`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="p-1.5 rounded-md bg-blue-50 text-blue-600 shrink-0">
              <FileText className="w-4 h-4" />
            </span>
            <h3 className="font-semibold text-slate-900 text-base leading-snug truncate" title={paper.title}>
              {paper.title || paper.original_filename || paper.filename}
            </h3>
          </div>

          <div className="flex flex-wrap items-center gap-y-1 gap-x-4 text-xs text-slate-500 mt-2">
            {paper.authors && (
              <span className="flex items-center gap-1">
                <Users className="w-3.5 h-3.5 text-slate-400" />
                <span className="truncate max-w-[200px]" title={paper.authors}>
                  {paper.authors}
                </span>
              </span>
            )}
            {paper.year && (
              <span className="flex items-center gap-1">
                <Calendar className="w-3.5 h-3.5 text-slate-400" />
                <span>{paper.year}</span>
              </span>
            )}
            <span className="flex items-center gap-1">
              <Layers className="w-3.5 h-3.5 text-slate-400" />
              <span>
                {isProcessing
                  ? 'Extracting text…'
                  : isFailed
                  ? 'Extraction failed'
                  : `${paper.page_count || 0} pgs · ${(paper.word_count || 0).toLocaleString()} words`}
              </span>
            </span>
            <span className="text-slate-400">({formatFileSize(paper.file_size)})</span>
          </div>
        </div>

        {/* Action icons */}
        <div className="flex items-center gap-1">
          {onDelete && (
            <button
              onClick={() => onDelete(paper.id)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
              title="Delete paper"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Abstract preview */}
      {abstract && (
        <p className="text-xs text-slate-600 mt-3 line-clamp-2 bg-slate-50 p-2.5 rounded-lg border border-slate-100">
          <span className="font-semibold text-slate-700">Abstract: </span>
          {abstract}
        </p>
      )}

      {/* Detected sections badges */}
      <div className="mt-3 flex flex-wrap gap-1 items-center">
        <span className="text-[11px] font-medium text-slate-400 mr-1">Sections:</span>
        {sections.length > 0 ? (
          sections.map((sec, i) => (
            <span
              key={i}
              className="inline-block text-[11px] px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 border border-slate-200"
            >
              {sec}
            </span>
          ))
        ) : (
          <span className="text-[11px] text-slate-400 italic">
            {isProcessing ? 'Detecting…' : 'No formal headings detected'}
          </span>
        )}
      </div>

      {/* Card Footer Actions */}
      <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
        {onSelect && (
          <label className="flex items-center space-x-2 text-xs text-slate-600 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={isSelected}
              onChange={() => onSelect(paper.id)}
              className="w-4 h-4 text-blue-600 rounded border-slate-300 focus:ring-blue-500"
            />
            <span>Select for Comparison</span>
          </label>
        )}

        {onSummarize && (
          <button
            onClick={() => onSummarize(paper)}
            className="flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800 transition ml-auto"
          >
            <span>Summarize Paper</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        )}
      </div>
    </div>
  );
}
