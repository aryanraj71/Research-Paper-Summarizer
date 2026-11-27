/**
 * Utility formatters for paper metadata, sizes, and timestamps.
 */

export function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

export function formatDate(dateString) {
  if (!dateString) return 'N/A';
  try {
    const d = new Date(dateString);
    return d.toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch {
    return dateString;
  }
}

export function truncateText(text, maxLength = 160) {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength).trim() + '...';
}

export function getMethodologyColor(method) {
  const map = {
    tfidf: 'bg-emerald-100 text-emerald-800 border-emerald-300',
    textrank: 'bg-indigo-100 text-indigo-800 border-indigo-300',
    bart: 'bg-purple-100 text-purple-800 border-purple-300',
    t5: 'bg-amber-100 text-amber-800 border-amber-300',
    gemini: 'bg-blue-100 text-blue-800 border-blue-300',
    groq: 'bg-orange-100 text-orange-800 border-orange-300',
    local: 'bg-gray-100 text-gray-800 border-gray-300',
  };
  return map[method?.toLowerCase()] || 'bg-slate-100 text-slate-800 border-slate-300';
}
