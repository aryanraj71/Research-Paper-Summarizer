import React from 'react';

// Display metadata for the four summarization methods.
export const MODEL_INFO = {
  tfidf: {
    label: 'TF-IDF',
    kind: 'Extractive',
    blurb: 'Picks the sentences that best match the paper’s overall vocabulary.',
  },
  textrank: {
    label: 'TextRank',
    kind: 'Extractive',
    blurb: 'Picks the sentences most connected to the rest of the paper (PageRank).',
  },
  bart: {
    label: 'BART',
    kind: 'Abstractive',
    blurb: 'Transformer (bart-large-cnn) that writes new sentences. Slow on CPU.',
  },
  t5: {
    label: 'T5',
    kind: 'Abstractive',
    blurb: 'Transformer (t5-base) that writes new sentences. Faster than BART.',
  },
};

export const SCORE_HELP =
  "ROUGE F1, 0–1, higher is better: how closely the model's overview matches the paper's own abstract, which the models never see. " +
  'R-1 = shared words, R-2 = shared word pairs, R-L = longest shared word sequence.';

export const formatScore = (value) => (typeof value === 'number' ? value.toFixed(3) : '–');

// Compact R-1 / R-2 / R-L chips. `best` maps a metric to the highest value
// among the summaries being compared, which is then highlighted.
export default function ScoreBadges({ scores, best = {}, size = 'sm' }) {
  if (!scores) {
    return (
      <span className="text-[11px] text-slate-400 italic" title="No abstract was found in this paper to score against.">
        Not scored (no abstract found)
      </span>
    );
  }
  const text = size === 'xs' ? 'text-[10px]' : 'text-[11px]';
  return (
    <div className="flex flex-wrap gap-1.5" title={SCORE_HELP}>
      {[
        ['rouge1', 'R-1'],
        ['rouge2', 'R-2'],
        ['rougeL', 'R-L'],
      ].map(([key, label]) => {
        const isBest = best[key] !== undefined && scores[key] === best[key];
        return (
          <span
            key={key}
            className={`${text} font-mono px-1.5 py-0.5 rounded border ${
              isBest
                ? 'bg-emerald-50 text-emerald-800 border-emerald-300 font-bold'
                : 'bg-slate-50 text-slate-700 border-slate-200'
            }`}
          >
            {label} {formatScore(scores[key])}
          </span>
        );
      })}
    </div>
  );
}
