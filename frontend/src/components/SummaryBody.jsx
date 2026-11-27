import React, { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';

const PREVIEW_WORDS = 150;

const countWords = (text) => (text ? text.split(/\s+/).filter(Boolean).length : 0);

// [{ title, sentences }]: the overview first, then each section of the paper.
export function summaryBlocks(summary) {
  const overview = summary.overview?.length ? summary.overview : summary.sentences || [];
  const blocks = overview.length ? [{ title: 'Overview', sentences: overview, isOverview: true }] : [];
  (summary.sections || []).forEach((s) => {
    if (s.sentences?.length) blocks.push({ title: s.title, sentences: s.sentences });
  });
  return blocks;
}

// Cut the blocks after `limit` words, ending the last sentence with an ellipsis.
function previewBlocks(blocks, limit) {
  const out = [];
  let used = 0;
  for (const block of blocks) {
    if (used >= limit) break;
    const sentences = [];
    for (const sentence of block.sentences) {
      const n = countWords(sentence);
      if (used + n <= limit) {
        sentences.push(sentence);
        used += n;
      } else {
        const words = sentence.split(/\s+/).slice(0, Math.max(0, limit - used));
        if (words.length) sentences.push(`${words.join(' ')}…`);
        used = limit;
        break;
      }
    }
    if (sentences.length) out.push({ ...block, sentences });
  }
  return out;
}

function Block({ block, extractive, textSize }) {
  return (
    <div>
      <h4
        className={`font-semibold mb-1.5 ${
          block.isOverview ? 'text-blue-800 text-xs uppercase tracking-wider' : 'text-slate-900 text-sm'
        }`}
      >
        {block.title}
      </h4>
      {extractive ? (
        <ul className="space-y-1.5">
          {block.sentences.map((s, i) => (
            <li key={i} className={`flex gap-2 ${textSize} text-slate-700 leading-relaxed`}>
              <span className="text-slate-300 select-none">•</span>
              <span>{s}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className={`${textSize} text-slate-700 leading-relaxed`}>{block.sentences.join(' ')}</p>
      )}
    </div>
  );
}

// Overview + section-by-section summary, collapsed to the first 150 words
// with a "Show more" toggle.
export default function SummaryBody({ summary, textSize = 'text-sm' }) {
  const [expanded, setExpanded] = useState(false);
  const extractive = (summary.kind || '').toLowerCase() === 'extractive';
  const blocks = summaryBlocks(summary);
  const total = blocks.reduce((n, b) => n + b.sentences.reduce((m, s) => m + countWords(s), 0), 0);
  const collapsible = total > PREVIEW_WORDS + 20;
  const shown = collapsible && !expanded ? previewBlocks(blocks, PREVIEW_WORDS) : blocks;
  const sectionCount = blocks.filter((b) => !b.isOverview).length;

  return (
    <div>
      <p className="text-[11px] text-slate-400 mb-3">
        {extractive
          ? 'Key sentences taken from the paper, section by section.'
          : 'Written by the model in its own words, section by section.'}
      </p>
      <div className="space-y-4">
        {shown.map((block, i) => (
          <Block key={`${block.title}-${i}`} block={block} extractive={extractive} textSize={textSize} />
        ))}
      </div>
      {collapsible && (
        <button
          onClick={() => setExpanded((v) => !v)}
          className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800"
        >
          {expanded ? (
            <>
              <ChevronUp className="w-3.5 h-3.5" /> Show less
            </>
          ) : (
            <>
              <ChevronDown className="w-3.5 h-3.5" /> Show more ({total - PREVIEW_WORDS} more words
              {sectionCount > 0 ? ` · ${sectionCount} sections` : ''})
            </>
          )}
        </button>
      )}
    </div>
  );
}
