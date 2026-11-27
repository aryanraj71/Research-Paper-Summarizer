import React from 'react';
import { Sliders } from 'lucide-react';

export const DETAIL_OPTIONS = [
  { id: 'brief', label: 'Brief', help: 'The main point of each section (about 300–500 words for a 10-page paper).' },
  { id: 'standard', label: 'Standard', help: 'Enough to understand each section (about 500–900 words for a 10-page paper).' },
  { id: 'detailed', label: 'Detailed', help: 'More of each section kept (about 900–1,300 words for a 10-page paper).' },
];

// Brief / Standard / Detailed: how much of each section the summary keeps.
// There is no fixed word limit: longer sections always get more space.
export default function DetailPicker({ value, onChange, disabled = false, showHelp = true }) {
  const current = DETAIL_OPTIONS.find((o) => o.id === value) || DETAIL_OPTIONS[1];
  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
        <Sliders className="w-3.5 h-3.5 text-slate-400" />
        <span className="font-medium">Detail:</span>
        <div className="inline-flex rounded-lg border border-slate-300 overflow-hidden">
          {DETAIL_OPTIONS.map((o, i) => (
            <button
              key={o.id}
              type="button"
              disabled={disabled}
              onClick={() => onChange(o.id)}
              title={o.help}
              className={`px-2.5 py-1 font-semibold disabled:opacity-50 ${i > 0 ? 'border-l border-slate-300' : ''} ${
                value === o.id ? 'bg-blue-600 text-white' : 'bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {o.label}
            </button>
          ))}
        </div>
      </div>
      {showHelp && (
        <p className="text-[11px] text-slate-400 max-w-md">
          {current.help} Each section of the paper is summarized; longer sections get more space.
        </p>
      )}
    </div>
  );
}
