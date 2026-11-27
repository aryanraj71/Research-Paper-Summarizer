import React, { useState, useEffect } from 'react';
import { Play, CheckCircle2, AlertCircle, Columns, Info } from 'lucide-react';
import {
  getPapers,
  summarizePaper,
  getSummaries,
  getModelScores,
  SUMMARY_METHODS,
} from '../services/api';
import SummaryCard from '../components/SummaryCard';
import DetailPicker from '../components/DetailPicker';
import LoadingIndicator from '../components/LoadingIndicator';
import { MODEL_INFO, SCORE_HELP, formatScore } from '../components/ScoreBadges';

// One-line accuracy shown under each model's name.
export function ModelScoreLine({ entry }) {
  if (!entry) return <span className="text-[10px] text-slate-400">Loading…</span>;
  if (entry.paper) {
    return (
      <span className="text-[10px] text-slate-600" title={SCORE_HELP}>
        This paper: <b>R-L {formatScore(entry.paper.rougeL)}</b>
      </span>
    );
  }
  if (entry.average) {
    return (
      <span className="text-[10px] text-slate-500" title={SCORE_HELP}>
        Avg R-L {formatScore(entry.average.rougeL)} ({entry.papers_scored} paper{entry.papers_scored === 1 ? '' : 's'})
      </span>
    );
  }
  return <span className="text-[10px] text-slate-400">Run it to see its score</span>;
}

export default function Summaries({ selectedPaperForSummary, setActiveTab, setComparePaperId }) {
  const [papers, setPapers] = useState([]);
  const [selectedPaperId, setSelectedPaperId] = useState('');
  const [method, setMethod] = useState('tfidf');
  const [detail, setDetail] = useState('standard');
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [currentSummary, setCurrentSummary] = useState(null);
  const [summariesList, setSummariesList] = useState([]);
  const [modelScores, setModelScores] = useState({});
  const [errorMsg, setErrorMsg] = useState('');

  const isExtractive = method === 'tfidf' || method === 'textrank';

  useEffect(() => {
    loadPapers();
  }, []);

  useEffect(() => {
    if (selectedPaperForSummary) setSelectedPaperId(selectedPaperForSummary.id);
  }, [selectedPaperForSummary]);

  useEffect(() => {
    setCurrentSummary(null);
    setErrorMsg('');
    if (selectedPaperId) {
      loadPaperSummaries(selectedPaperId);
      loadScores(selectedPaperId);
    }
  }, [selectedPaperId]);

  const loadPapers = async () => {
    try {
      const data = (await getPapers()).filter((p) => p.status === 'processed');
      setPapers(data);
      if (data.length > 0 && !selectedPaperId && !selectedPaperForSummary) {
        setSelectedPaperId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load papers:', err);
    }
  };

  const loadScores = async (paperId) => {
    try {
      setModelScores(await getModelScores(paperId));
    } catch (err) {
      console.error('Failed to load model scores:', err);
    }
  };

  const loadPaperSummaries = async (paperId) => {
    try {
      setHistoryLoading(true);
      setSummariesList(await getSummaries(paperId));
    } catch (err) {
      console.error('Failed to load summaries:', err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleGenerateSummary = async () => {
    if (!selectedPaperId) {
      setErrorMsg('Please select a research paper first.');
      return;
    }
    setLoading(true);
    setErrorMsg('');
    setCurrentSummary(null);
    try {
      const result = await summarizePaper(selectedPaperId, method, { detail });
      setCurrentSummary(result);
      await Promise.all([loadPaperSummaries(selectedPaperId), loadScores(selectedPaperId)]);
    } catch (err) {
      setErrorMsg(err.message || 'Summarization failed.');
    } finally {
      setLoading(false);
    }
  };

  const openComparison = () => {
    if (setComparePaperId) setComparePaperId(selectedPaperId);
    if (setActiveTab) setActiveTab('summary-compare');
  };

  const otherSummaries = summariesList.filter((s) => !currentSummary || s.method !== currentSummary.method);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Research Paper Summarization Engine</h2>
          <p className="text-sm text-slate-500">
            Compare Traditional NLP (TF-IDF, TextRank) with Deep Learning Transformers (BART, T5).
          </p>
        </div>
        <button
          onClick={openComparison}
          disabled={!selectedPaperId}
          className="flex items-center gap-2 px-3.5 py-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-lg text-xs font-semibold shadow-xs transition self-start disabled:opacity-50"
        >
          <Columns className="w-4 h-4" />
          <span>Compare models side by side</span>
        </button>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
              Select Paper to Summarize
            </label>
            <select
              value={selectedPaperId}
              onChange={(e) => setSelectedPaperId(e.target.value)}
              className="w-full text-sm border border-slate-300 rounded-lg px-3 py-2 bg-slate-50/50 focus:bg-white focus:ring-2 focus:ring-blue-500 focus:outline-hidden"
            >
              {papers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title || p.original_filename}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="flex items-center gap-1 text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
              Summarization Algorithm
              <span title={SCORE_HELP}>
                <Info className="w-3.5 h-3.5 text-slate-400" />
              </span>
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {SUMMARY_METHODS.map((id) => (
                <button
                  key={id}
                  onClick={() => setMethod(id)}
                  title={MODEL_INFO[id].blurb}
                  className={`p-2.5 rounded-lg border text-left transition ${
                    method === id
                      ? 'border-blue-600 bg-blue-50 text-blue-800'
                      : 'border-slate-200 hover:bg-slate-50 text-slate-700'
                  }`}
                >
                  <div className="text-xs font-bold leading-tight">{MODEL_INFO[id].label}</div>
                  <div className="text-[10px] text-slate-400 mt-0.5">{MODEL_INFO[id].kind}</div>
                  <div className="mt-1 leading-tight">
                    <ModelScoreLine entry={modelScores[id]} />
                  </div>
                </button>
              ))}
            </div>
            <p className="text-[11px] text-slate-400 mt-2">{MODEL_INFO[method].blurb}</p>
          </div>
        </div>

        <div className="pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-4">
          <DetailPicker value={detail} onChange={setDetail} disabled={loading} />

          <button
            onClick={handleGenerateSummary}
            disabled={loading || !selectedPaperId}
            className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold text-sm shadow-xs transition disabled:opacity-50"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{loading ? 'Generating Summary...' : `Run ${MODEL_INFO[method].label} Summarizer`}</span>
          </button>
        </div>

        {errorMsg && (
          <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
      </div>

      {loading && (
        <LoadingIndicator
          message={`Running ${MODEL_INFO[method].label}...`}
          subtext={
            isExtractive
              ? 'Finding the sections of the paper and ranking the sentences in each.'
              : 'BART and T5 run on the CPU here and summarize every section in turn: expect several minutes, longer the first time while the model loads.'
          }
        />
      )}

      {currentSummary && (
        <div className="space-y-2">
          <div className="flex items-center space-x-2 text-sm font-semibold text-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Latest Summary Generated</span>
          </div>
          <SummaryCard summary={currentSummary} />
        </div>
      )}

      <div className="space-y-4 pt-4 border-t border-slate-200">
        <h3 className="font-semibold text-slate-900 text-base">
          {currentSummary ? 'Other Summaries for This Paper' : 'Summaries for Selected Paper'} ({otherSummaries.length})
        </h3>

        {historyLoading ? (
          <LoadingIndicator message="Fetching saved summaries..." />
        ) : otherSummaries.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-slate-400 text-sm">
            {currentSummary
              ? 'No other models have been run on this paper yet.'
              : 'No summaries generated yet for this paper. Click "Run" above.'}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {otherSummaries.map((s) => (
              <SummaryCard key={s.id || s.method} summary={s} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
