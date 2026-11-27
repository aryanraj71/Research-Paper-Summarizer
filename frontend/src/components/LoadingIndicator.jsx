import React from 'react';
import { Loader2 } from 'lucide-react';

export default function LoadingIndicator({ message = 'Processing with NLP engine...', subtext = '' }) {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center bg-white rounded-xl border border-slate-200 shadow-sm">
      <Loader2 className="w-10 h-10 text-blue-600 animate-spin mb-4" />
      <h3 className="text-base font-semibold text-slate-800">{message}</h3>
      {subtext && <p className="text-sm text-slate-500 mt-1 max-w-md">{subtext}</p>}
    </div>
  );
}
