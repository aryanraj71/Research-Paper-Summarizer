import axios from 'axios';

// Base API configuration with fallback to direct localhost:8000
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 300000, // 5 minutes for heavy model inference / comparison
});

// Interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail = error.response?.data?.detail;
    const message = (typeof detail === 'string' ? detail : null) || error.message || 'Network Error';
    console.error('API Error:', message);
    return Promise.reject(new Error(message, { cause: error }));
  }
);

// Papers & Upload
export const getPapers = async (skip = 0, limit = 50) => {
  const response = await apiClient.get('/papers', { params: { skip, limit } });
  return response.data;
};

export const getPaper = async (paperId) => {
  const response = await apiClient.get(`/papers/${paperId}`);
  return response.data;
};

export const uploadPapers = async (formData, onProgress) => {
  const response = await apiClient.post('/papers/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(percent);
      }
    },
  });
  return response.data;
};

export const deletePaper = async (paperId) => {
  const response = await apiClient.delete(`/papers/${paperId}`);
  return response.data;
};

export const getDashboardStats = async () => {
  const response = await apiClient.get('/dashboard/stats');
  return response.data;
};

// Summarization
// POST /papers/{id}/summarize/{method}; options go in the query string.
// Each summary carries ROUGE scores against the paper's own abstract.
export const SUMMARY_METHODS = ['tfidf', 'textrank', 'bart', 't5'];

const normalizeSummary = (s) => ({
  ...s,
  method: String(s.summary_type || '').toLowerCase(),
  summary_text: s.content || '',
  sentences: s.sentences && s.sentences.length ? s.sentences : [s.content || ''],
  overview: s.overview && s.overview.length ? s.overview : s.sentences || [],
  sections: s.sections || [],
});

export const summarizePaper = async (paperId, method, options = {}) => {
  const response = await apiClient.post(`/papers/${paperId}/summarize/${method}`, null, {
    params: options,
    timeout: 900000, // BART / T5 can take several minutes on a CPU
  });
  return normalizeSummary(response.data);
};

// detail: 'brief' | 'standard' | 'detailed' (how much of each section is kept)
export const summarizeTFIDF = (paperId, detail = 'standard') => summarizePaper(paperId, 'tfidf', { detail });
export const summarizeTextRank = (paperId, detail = 'standard') => summarizePaper(paperId, 'textrank', { detail });
export const summarizeBART = (paperId, detail = 'standard') => summarizePaper(paperId, 'bart', { detail });
export const summarizeT5 = (paperId, detail = 'standard') => summarizePaper(paperId, 't5', { detail });

export const getSummaries = async (paperId) => {
  const response = await apiClient.get(`/papers/${paperId}/summaries`);
  return response.data.map(normalizeSummary);
};

// Papers that already have summaries, with the methods run on each.
export const getSummariesOverview = async () => {
  const response = await apiClient.get('/summaries/overview');
  return response.data;
};

// Per-method ROUGE: for one paper (if given) and averaged over all papers.
export const getModelScores = async (paperId) => {
  const response = await apiClient.get('/summaries/model-scores', {
    params: paperId ? { paper_id: paperId } : {},
  });
  return response.data;
};

// Downloads a PDF of one summary, or several side by side.
export const downloadSummaryPdf = async (paperId, methods) => {
  try {
    const response = await apiClient.get(`/papers/${paperId}/summaries/pdf`, {
      params: { methods: methods.join(',') },
      responseType: 'blob',
    });
    const disposition = response.headers['content-disposition'] || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const url = URL.createObjectURL(response.data);
    const link = document.createElement('a');
    link.href = url;
    link.download = match ? match[1] : `summary_${methods.join('_')}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (err) {
    // Error bodies arrive as a Blob because of responseType: 'blob'.
    const blob = err?.cause?.response?.data;
    if (blob instanceof Blob) {
      try {
        const detail = JSON.parse(await blob.text()).detail;
        if (detail) throw new Error(detail);
      } catch (parseErr) {
        if (parseErr instanceof Error && parseErr.message) throw parseErr;
      }
    }
    throw err;
  }
};

// Comparison & Semantic Analysis
// Backend row labels -> the dimension keys used by ComparisonTable.
const DIMENSION_KEYS = {
  'research problem': 'research_problem',
  objectives: 'research_objectives',
  methodology: 'methodology',
  datasets: 'dataset_used',
  algorithms: 'algorithms_or_models',
  metrics: 'evaluation_metrics',
  'main findings': 'main_findings',
  limitations: 'limitations',
  'future scope': 'future_scope',
};

const cellText = (value) => {
  if (Array.isArray(value)) return value.length > 0 ? value.join(', ') : 'Not found in paper';
  return value || 'Not found in paper';
};

const normalizeComparison = (data) => {
  const paperIds = data.paper_ids || [];
  const paperTitles = data.paper_titles || [];
  const titleById = Object.fromEntries(paperIds.map((id, i) => [id, paperTitles[i] || id]));

  // Rows of {dimension, values: [{paper_id, value}]} -> {paperId: {dimensionKey: text}}
  const structuredTable = {};
  (Array.isArray(data.comparison_table) ? data.comparison_table : []).forEach((row) => {
    const key = DIMENSION_KEYS[String(row.dimension || '').toLowerCase()];
    if (!key) return;
    (row.values || []).forEach((cell) => {
      structuredTable[cell.paper_id] = structuredTable[cell.paper_id] || {};
      structuredTable[cell.paper_id][key] = cellText(cell.value);
    });
  });

  // {clusters: {label: [paperId]}} -> [{papers: [title]}]
  const clusterMap = data.clusters?.clusters || {};
  const clusters = Object.keys(clusterMap)
    .sort()
    .map((label) => ({ papers: clusterMap[label].map((id) => titleById[id] || id) }));

  const researchGaps = (data.research_gaps || []).map((gap) => ({
    ...gap,
    category: gap.gap_type,
  }));

  return {
    ...data,
    paper_titles: paperTitles,
    structured_table: structuredTable,
    clusters,
    research_gaps: researchGaps,
  };
};

export const comparePapers = async (paperIds) => {
  const response = await apiClient.post('/papers/compare', { paper_ids: paperIds });
  return normalizeComparison(response.data);
};

export const getComparison = async (comparisonId) => {
  const response = await apiClient.get(`/comparisons/${comparisonId}`);
  return normalizeComparison(response.data);
};

export const getComparisons = async () => {
  const response = await apiClient.get('/comparisons');
  return response.data;
};

// Report Generation
// A report is built from a saved comparison, so reportData must carry
// comparison_id. Generation runs in the background: poll getReports for status.
export const generateReport = async (reportData) => {
  const response = await apiClient.post('/reports/generate', reportData);
  return response.data;
};

export const getReports = async () => {
  const response = await apiClient.get('/reports');
  return response.data.map((r) => ({ ...r, id: r.report_id }));
};

export const getReport = async (reportId) => {
  const response = await apiClient.get(`/reports/${reportId}`);
  return response.data;
};

export const getDownloadUrl = (reportId, format = 'pdf') => {
  return `${API_BASE_URL}/reports/${reportId}/download/${format}`;
};

export default apiClient;
