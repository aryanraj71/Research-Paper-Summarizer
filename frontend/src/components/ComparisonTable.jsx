import React from 'react';
import { Layers, AlertCircle } from 'lucide-react';

const DIMENSIONS = [
  { key: 'research_problem', label: '1. Research Problem' },
  { key: 'research_objectives', label: '2. Research Objectives' },
  { key: 'methodology', label: '3. Methodology' },
  { key: 'dataset_used', label: '4. Dataset Used' },
  { key: 'algorithms_or_models', label: '5. Algorithms / Models' },
  { key: 'evaluation_metrics', label: '6. Evaluation Metrics' },
  { key: 'main_findings', label: '7. Main Findings' },
  { key: 'limitations', label: '8. Limitations' },
  { key: 'future_scope', label: '9. Future Scope' },
];

export default function ComparisonTable({ papers = [], comparisonData = {} }) {
  if (!papers || papers.length === 0) {
    return (
      <div className="p-8 text-center bg-slate-50 border border-slate-200 rounded-xl text-slate-500 text-sm">
        No papers selected for comparison. Please select 2 or more papers.
      </div>
    );
  }

  const renderCellContent = (value) => {
    if (!value || value === 'Not found in paper') {
      return (
        <span className="text-slate-400 italic text-xs flex items-center gap-1">
          <AlertCircle className="w-3 h-3 text-slate-300 shrink-0" />
          Not found in paper
        </span>
      );
    }
    return <span className="text-slate-700 text-xs leading-relaxed">{value}</span>;
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-xs overflow-hidden">
      <div className="p-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Layers className="w-4 h-4 text-blue-600" />
          <h3 className="font-semibold text-slate-800 text-sm">
            9-Dimensional Comparative Analysis Table
          </h3>
        </div>
        <span className="text-xs text-slate-500 font-medium">
          {papers.length} Papers Under Review
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-100/70 border-b border-slate-200 text-xs font-semibold text-slate-700">
              <th className="p-3 w-48 shrink-0 border-r border-slate-200">Comparison Dimension</th>
              {papers.map((p) => (
                <th key={p.id} className="p-3 min-w-[240px] max-w-[320px] border-r border-slate-200 last:border-r-0">
                  <div className="font-bold text-slate-900 truncate" title={p.title || p.filename}>
                    {p.title || p.filename}
                  </div>
                  <div className="text-[11px] font-normal text-slate-500 truncate">
                    {p.authors || 'Authors N/A'} {p.year ? `(${p.year})` : ''}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {DIMENSIONS.map((dim, idx) => (
              <tr key={dim.key} className={idx % 2 === 0 ? 'bg-white' : 'bg-slate-50/40'}>
                <td className="p-3 font-medium text-xs text-slate-900 border-r border-slate-200 bg-slate-50/80">
                  {dim.label}
                </td>
                {papers.map((p) => {
                  const paperMetrics = comparisonData[p.id] || p.comparison_metrics || {};
                  const val = paperMetrics[dim.key];
                  return (
                    <td key={p.id} className="p-3 align-top border-r border-slate-200 last:border-r-0">
                      {renderCellContent(val)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
