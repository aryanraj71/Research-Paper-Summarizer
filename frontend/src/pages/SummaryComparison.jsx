import React, { useState, useEffect, useMemo } from 'react';
import {
  Columns,
  FileText,
  CheckSquare,
  Square,
  Play,
  Download,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Clock,
  RefreshCw,
  Trophy,
} from 'lucide-react';
import {
  getSummariesOverview,
  getSummaries,
  getModelScores,
  summarizePaper,
  downloadSummaryPdf,
  SUMMARY_METHODS,
} from '../services/api';
import LoadingIndicator from '../components/LoadingIndicator';
import DetailPicker from '../components/DetailPicker';
import SummaryBody from '../components/SummaryBody';
import ScoreBadges, { MODEL_INFO, SCORE_HELP, formatScore } from '../components/ScoreBadges';
import { getMethodologyColor, formatDate } from '../utils/formatters';

const METRICS = ['rouge1', 'rouge2', 'rougeL'];

function bestScores(summaries) {
  const best = {};
  METRICS.forEach((key) => {
    const values = summaries.map((s) => s.scores?.[key]).filter((v) => typeof v === 'number');
    if (values.length > 1) best[key] = Math.max(...values);
  });
  return best;
}

function ComparisonColumn({ summary, best }) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');

  const handleDownload = async () => {
    setDownloading(true);
    setError('');
    try {
      await downloadSummaryPdf(summary.paper_id, [summary.method]);
    } catch (err) {
      setError(err.message || 'Download failed.');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="flex-1 min-w-[280px] flex flex-col">
      <div className="p-4 bg-slate-50 border-b border-slate-200 space-y-2">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className={`px-2 py-0.5 text-xs font-bold uppercase rounded-md border ${getMethodologyColor(summary.method)}`}>
              {summary.label}
            </span>
            <span className="text-[11px] text-slate-500">{summary.kind}</span>
          </div>
          <button
            onClick={handleDownload}
            disabled={downloading}
            className="flex items-center gap-1 px-2 py-1 text-[11px] font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 border border-rose-200 rounded-md transition disabled:opacity-50"
            title={`Download the ${summary.label} summary as PDF`}
          >
            {downloading ? <Loader2 className="w-3 h-3 animate-spin" /> : <Download className="w-3 h-3" />}
            PDF
          </button>
        </div>
        <ScoreBadges scores={summary.scores} best={best} size="xs" />
        <p className="text-[10px] text-slate-400">
          {summary.word_count} words · {(summary.sections || []).length} sections
        </p>
        {error && <p className="text-[11px] text-rose-600">{error}</p>}
      </div>
      <div className="p-4 flex-1">
        <SummaryBody summary={summary} textSize="text-[13px]" />
        {summary.note && <p className="mt-3 text-xs text-amber-700">{summary.note}</p>}
      </div>
    </div>
  );
}

export default function SummaryComparison({ comparePaperId, setActiveTab }) {
  const [overview, setOverview] = useState([]);
  const [overviewLoading, setOverviewLoading] = useState(true);
  const [paperId, setPaperId] = useState(comparePaperId || '');
  const [existing, setExisting] = useState({});
  const [modelScores, setModelScores] = useState({});
  const [selected, setSelected] = useState([]);
  const [detail, setDetail] = useState('standard');
  const [rerun, setRerun] = useState(false);
  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState({});
  const [results, setResults] = useState([]);
  const [errorMsg, setErrorMsg] = useState('');
  const [pdfLoading, setPdfLoading] = useState(false);

  useEffect(() => {
    loadOverview();
  }, []);

  useEffect(() => {
    if (comparePaperId) setPaperId(comparePaperId);
  }, [comparePaperId]);

  useEffect(() => {
    setResults([]);
    setProgress({});
    setErrorMsg('');
    if (!paperId) return;
    loadPaper(paperId, true);
  }, [paperId]);

  const loadOverview = async () => {
    try {
      setOverviewLoading(true);
      const data = await getSummariesOverview();
      setOverview(data);
      if (!paperId && data.length > 0) setPaperId(data[0].paper_id);
    } catch (err) {
      console.error('Failed to load summarized papers:', err);
    } finally {
      setOverviewLoading(false);
    }
  };

  const loadPaper = async (id, preselect) => {
    try {
      const [summaries, scores] = await Promise.all([getSummaries(id), getModelScores(id)]);
      const byMethod = Object.fromEntries(summaries.map((s) => [s.method, s]));
      setExisting(byMethod);
      setModelScores(scores);
      if (preselect) {
        const done = SUMMARY_METHODS.filter((m) => byMethod[m]);
        setSelected(done.length >= 2 ? done : SUMMARY_METHODS.filter((m) => m === 'tfidf' || m === 'textrank'));
      }
      return byMethod;
    } catch (err) {
      console.error('Failed to load summaries:', err);
      return {};
    }
  };

  const toggle = (method) =>
    setSelected((prev) =>
      prev.includes(method) ? prev.filter((m) => m !== method) : SUMMARY_METHODS.filter((m) => [...prev, method].includes(m))
    );

  // Generate when missing, made at another detail level, or when asked to re-run.
  const needsRun = (m) => rerun || !existing[m] || existing[m].params?.detail !== detail;

  const handleCompare = async () => {
    if (selected.length < 2) {
      setErrorMsg('Select at least 2 models to compare.');
      return;
    }
    setRunning(true);
    setErrorMsg('');
    setResults([]);

    const toRun = selected.filter((m) => needsRun(m));
    const initial = Object.fromEntries(selected.map((m) => [m, toRun.includes(m) ? 'queued' : 'done']));
    setProgress(initial);

    // Fast extractive methods first so their results appear quickly.
    const failures = [];
    for (const method of toRun) {
      setProgress((p) => ({ ...p, [method]: 'running' }));
      try {
        const options = { detail, force: rerun };
        await summarizePaper(paperId, method, options);
        setProgress((p) => ({ ...p, [method]: 'done' }));
      } catch (err) {
        failures.push(`${MODEL_INFO[method].label}: ${err.message}`);
        setProgress((p) => ({ ...p, [method]: 'error' }));
      }
    }

    const byMethod = await loadPaper(paperId, false);
    setResults(selected.map((m) => byMethod[m]).filter(Boolean));
    if (failures.length) setErrorMsg(failures.join(' | '));
    setRunning(false);
    loadOverview();
  };

  const handleComparisonPdf = async () => {
    setPdfLoading(true);
    try {
      await downloadSummaryPdf(paperId, results.map((r) => r.method));
    } catch (err) {
      setErrorMsg(err.message || 'PDF download failed.');
    } finally {
      setPdfLoading(false);
    }
  };

  const best = useMemo(() => bestScores(results), [results]);
  const winner = useMemo(() => {
    const scored = results.filter((r) => r.scores);
    if (scored.length < 2) return null;
    return scored.reduce((a, b) => (b.scores.rougeL > a.scores.rougeL ? b : a));
  }, [results]);

  const currentPaper = overview.find((o) => o.paper_id === paperId);
  const needsSlowModel = selected.some((m) => (m === 'bart' || m === 't5') && needsRun(m));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">Compare Summaries Side by Side</h2>
        <p className="text-sm text-slate-500">
          Pick a summarized paper, choose the models to compare, and read their summaries next to each other.
        </p>
      </div>

      {/* Summarized papers */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-slate-100">
          <h3 className="font-semibold text-slate-800 text-sm flex items-center gap-2">
            <FileText className="w-4 h-4 text-blue-600" />
            <span>Summarized Papers ({overview.length})</span>
          </h3>
          <button
            onClick={loadOverview}
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-50 border border-slate-200 rounded-lg transition"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>

        {overviewLoading ? (
          <LoadingIndicator message="Loading summarized papers..." />
        ) : overview.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No papers have been summarized yet.{' '}
            <button onClick={() => setActiveTab && setActiveTab('summaries')} className="text-blue-600 font-semibold hover:underline">
              Summarize a paper first
            </button>
            .
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {overview.map((entry) => {
              const active = entry.paper_id === paperId;
              return (
                <button
                  key={entry.paper_id}
                  onClick={() => setPaperId(entry.paper_id)}
                  className={`text-left p-3 rounded-xl border transition ${
                    active ? 'border-blue-600 bg-blue-50/60 shadow-xs' : 'border-slate-200 hover:border-slate-300 bg-white'
                  }`}
                >
                  <p className="text-sm font-semibold text-slate-900 truncate" title={entry.title}>
                    {entry.title}
                  </p>
                  <div className="flex flex-wrap gap-1 mt-2">
                    {SUMMARY_METHODS.filter((m) => entry.methods[m]).map((m) => (
                      <span key={m} className={`text-[10px] px-1.5 py-0.5 rounded border font-semibold ${getMethodologyColor(m)}`}>
                        {MODEL_INFO[m].label} · R-L {formatScore(entry.methods[m].scores?.rougeL)}
                      </span>
                    ))}
                  </div>
                  <p className="text-[10px] text-slate-400 mt-1.5">Last summarized {formatDate(entry.last_summarized)}</p>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Model picker */}
      {paperId && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-slate-100">
            <h3 className="font-semibold text-slate-800 text-sm flex items-center gap-2">
              <Columns className="w-4 h-4 text-blue-600" />
              <span>Choose Models to Compare ({selected.length} selected)</span>
            </h3>
            <span className="text-[11px] text-slate-400" title={SCORE_HELP}>
              Accuracy = ROUGE-L vs. the paper's abstract
            </span>
          </div>

          {currentPaper && currentPaper.has_abstract === false && (
            <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg p-2.5">
              No abstract was found in this paper, so its summaries cannot be scored. The text comparison still works.
            </p>
          )}

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {SUMMARY_METHODS.map((m) => {
              const isOn = selected.includes(m);
              const entry = modelScores[m];
              const state = progress[m];
              return (
                <button
                  key={m}
                  onClick={() => !running && toggle(m)}
                  disabled={running}
                  className={`text-left p-3 rounded-xl border transition ${
                    isOn ? 'border-blue-600 bg-blue-50/60' : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                      {isOn ? <CheckSquare className="w-4 h-4 text-blue-600" /> : <Square className="w-4 h-4 text-slate-400" />}
                      {MODEL_INFO[m].label}
                    </span>
                    {state === 'running' && <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />}
                    {state === 'queued' && <Clock className="w-4 h-4 text-slate-400" />}
                    {state === 'done' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                    {state === 'error' && <AlertCircle className="w-4 h-4 text-rose-600" />}
                  </div>
                  <p className="text-[10px] text-slate-400 mt-0.5">{MODEL_INFO[m].kind}</p>
                  <div className="mt-2 text-[11px] leading-snug">
                    {entry?.paper ? (
                      <span className="text-slate-700">
                        This paper: <b>R-L {formatScore(entry.paper.rougeL)}</b>
                      </span>
                    ) : (
                      <span className="text-slate-500">
                        Not run on this paper yet
                        {m === 'bart' || m === 't5' ? ' (takes minutes)' : ''}
                      </span>
                    )}
                    {entry?.average && (
                      <span className="block text-slate-400">
                        Avg R-L {formatScore(entry.average.rougeL)} over {entry.papers_scored} paper
                        {entry.papers_scored === 1 ? '' : 's'}
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-4">
            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-600">
              <DetailPicker value={detail} onChange={setDetail} disabled={running} showHelp={false} />
              <label className="flex items-center gap-2 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={rerun}
                  onChange={(e) => setRerun(e.target.checked)}
                  className="w-4 h-4 text-blue-600 rounded border-slate-300"
                />
                Re-run models that already have a summary
              </label>
            </div>
            <button
              onClick={handleCompare}
              disabled={running || selected.length < 2}
              className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-semibold text-sm shadow-xs transition disabled:opacity-50"
            >
              {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
              <span>{running ? 'Generating summaries...' : `Compare ${selected.length} Models`}</span>
            </button>
          </div>

          {needsSlowModel && !running && (
            <p className="text-[11px] text-slate-500">
              BART and T5 run on the CPU here and summarize every section in turn: several minutes per paper each (longer on first use). Summaries
              that already exist are reused unless you tick “Re-run”.
            </p>
          )}

          {errorMsg && (
            <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2 text-sm">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}
        </div>
      )}

      {running && (
        <LoadingIndicator
          message="Generating the missing summaries..."
          subtext="Each model's status is shown on its card above."
        />
      )}

      {/* Results */}
      {!running && results.length > 0 && (
        <div className="space-y-4">
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
              <h3 className="font-semibold text-slate-900 text-sm">Accuracy comparison</h3>
              <button
                onClick={handleComparisonPdf}
                disabled={pdfLoading}
                className="flex items-center gap-1.5 px-3.5 py-2 bg-rose-50 hover:bg-rose-100 text-rose-700 font-semibold text-xs rounded-lg border border-rose-200 transition disabled:opacity-50"
              >
                {pdfLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                Download comparison PDF
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-left text-slate-500 border-b border-slate-200">
                    <th className="py-2 pr-4 font-semibold">Model</th>
                    <th className="py-2 pr-4 font-semibold">Type</th>
                    <th className="py-2 pr-4 font-semibold">ROUGE-1</th>
                    <th className="py-2 pr-4 font-semibold">ROUGE-2</th>
                    <th className="py-2 pr-4 font-semibold">ROUGE-L</th>
                    <th className="py-2 font-semibold">Length</th>
                  </tr>
                </thead>
                <tbody>
                  {results.map((r) => (
                    <tr key={r.method} className="border-b border-slate-100 last:border-0">
                      <td className="py-2 pr-4 font-semibold text-slate-900">
                        <span className="flex items-center gap-1.5">
                          {r.label}
                          {winner && winner.method === r.method && (
                            <Trophy className="w-3.5 h-3.5 text-amber-500" title="Highest ROUGE-L" />
                          )}
                        </span>
                      </td>
                      <td className="py-2 pr-4 text-slate-500">{r.kind}</td>
                      {METRICS.map((k) => (
                        <td
                          key={k}
                          className={`py-2 pr-4 font-mono ${best[k] !== undefined && r.scores?.[k] === best[k] ? 'text-emerald-700 font-bold' : 'text-slate-700'}`}
                        >
                          {formatScore(r.scores?.[k])}
                        </td>
                      ))}
                      <td className="py-2 text-slate-500">{r.word_count} words</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-[11px] text-slate-400 mt-3">{SCORE_HELP}</p>
          </div>

          <div className="bg-white border border-slate-300 rounded-2xl shadow-xs overflow-x-auto">
            <div className="flex divide-x-2 divide-slate-300 min-w-full">
              {results.map((r) => (
                <ComparisonColumn key={r.method} summary={r} best={best} />
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
