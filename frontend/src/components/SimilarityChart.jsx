import React from 'react';
import { Network, Grid, Tag } from 'lucide-react';

export default function SimilarityChart({ matrix = [], paperTitles = [], clusters = [] }) {
  if (!matrix || matrix.length === 0 || !paperTitles || paperTitles.length === 0) {
    return (
      <div className="p-8 text-center bg-slate-50 border border-slate-200 rounded-xl text-slate-500 text-sm">
        No similarity matrix available yet. Compare at least 2 papers.
      </div>
    );
  }

  // Get color intensity based on cosine similarity [0.0, 1.0]
  const getCellColor = (val) => {
    if (val >= 0.85) return 'bg-blue-600 text-white font-bold';
    if (val >= 0.70) return 'bg-blue-500 text-white font-medium';
    if (val >= 0.50) return 'bg-blue-300 text-slate-900';
    if (val >= 0.30) return 'bg-blue-100 text-slate-800';
    return 'bg-slate-100 text-slate-500';
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-100">
        <div className="flex items-center space-x-2">
          <Grid className="w-5 h-5 text-blue-600" />
          <h3 className="font-semibold text-slate-900 text-sm">
            Semantic Cosine Similarity Matrix (Sentence-BERT: all-MiniLM-L6-v2)
          </h3>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <span className="inline-block w-3 h-3 bg-blue-100 rounded-xs" /> Low
          <span className="inline-block w-3 h-3 bg-blue-300 rounded-xs" /> Med
          <span className="inline-block w-3 h-3 bg-blue-600 rounded-xs" /> High
        </div>
      </div>

      {/* Heatmap Grid */}
      <div className="overflow-x-auto">
        <div className="inline-block min-w-full">
          <table className="border-collapse text-xs">
            <thead>
              <tr>
                <th className="p-2 border border-slate-200 bg-slate-50 font-semibold text-slate-600"></th>
                {paperTitles.map((t, idx) => (
                  <th
                    key={idx}
                    className="p-2 border border-slate-200 bg-slate-50 font-semibold text-slate-700 max-w-[140px] truncate"
                    title={t}
                  >
                    P{idx + 1}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {matrix.map((row, rIdx) => (
                <tr key={rIdx}>
                  <td
                    className="p-2 border border-slate-200 bg-slate-50 font-semibold text-slate-700 max-w-[140px] truncate"
                    title={paperTitles[rIdx]}
                  >
                    P{rIdx + 1}
                  </td>
                  {row.map((val, cIdx) => (
                    <td
                      key={cIdx}
                      className={`p-3 text-center border border-slate-200 transition-colors ${getCellColor(
                        val
                      )}`}
                      title={`Sim(P${rIdx + 1}, P${cIdx + 1}): ${(val * 100).toFixed(1)}%`}
                    >
                      {(val * 100).toFixed(0)}%
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Paper Labels Reference */}
      <div className="pt-2 border-t border-slate-100">
        <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
          Paper Key Index:
        </h4>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
          {paperTitles.map((t, i) => (
            <div key={i} className="flex items-center gap-2 text-slate-700 truncate">
              <span className="font-bold text-blue-600 shrink-0">P{i + 1}:</span>
              <span className="truncate" title={t}>
                {t}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* K-Means Clustering Results */}
      {clusters && clusters.length > 0 && (
        <div className="pt-4 border-t border-slate-100">
          <div className="flex items-center space-x-2 mb-3">
            <Network className="w-4 h-4 text-indigo-600" />
            <h4 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Scikit-Learn K-Means Semantic Clusters
            </h4>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {clusters.map((cluster, cIdx) => (
              <div
                key={cIdx}
                className="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs space-y-2"
              >
                <div className="flex items-center justify-between font-bold text-slate-800">
                  <span className="flex items-center gap-1.5">
                    <Tag className="w-3.5 h-3.5 text-indigo-500" />
                    Cluster {cIdx + 1}
                  </span>
                  <span className="text-[11px] font-normal text-slate-500">
                    {cluster.papers?.length || 0} papers
                  </span>
                </div>
                {cluster.dominant_keywords && (
                  <p className="text-[11px] text-slate-600">
                    <span className="font-semibold text-slate-700">Themes: </span>
                    {cluster.dominant_keywords.join(', ')}
                  </p>
                )}
                <ul className="list-disc list-inside space-y-1 text-slate-600">
                  {cluster.papers?.map((pTitle, pIdx) => (
                    <li key={pIdx} className="truncate" title={pTitle}>
                      {pTitle}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
