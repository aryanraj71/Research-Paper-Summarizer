import React, { useState, useRef } from 'react';
import { Upload, FileCheck, AlertCircle, X, CheckCircle2 } from 'lucide-react';
import { uploadPapers } from '../services/api';
import { formatFileSize } from '../utils/formatters';

export default function FileUploader({ onUploadComplete }) {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [errorMessage, setErrorMessage] = useState('');
  const [successResults, setSuccessResults] = useState(null);
  const fileInputRef = useRef(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      addFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      addFiles(Array.from(e.target.files));
    }
  };

  const addFiles = (files) => {
    setErrorMessage('');
    const validPdfs = files.filter((f) => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf'));
    if (validPdfs.length !== files.length) {
      setErrorMessage('Some files were ignored: Only PDF documents are accepted.');
    }
    // Filter duplicates
    const combined = [...selectedFiles, ...validPdfs].filter(
      (v, i, a) => a.findIndex((t) => t.name === v.name && t.size === v.size) === i
    );
    setSelectedFiles(combined);
  };

  const removeFile = (index) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUploadSubmit = async () => {
    if (selectedFiles.length === 0) return;
    setUploading(true);
    setUploadProgress(0);
    setErrorMessage('');
    setSuccessResults(null);

    const formData = new FormData();
    selectedFiles.forEach((file) => {
      formData.append('files', file);
    });

    try {
      const result = await uploadPapers(formData, (progress) => {
        setUploadProgress(progress);
      });
      setSuccessResults(result);
      setSelectedFiles([]);
      if (onUploadComplete) {
        onUploadComplete(result);
      }
    } catch (err) {
      setErrorMessage(err.message || 'Failed to upload research papers.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Drag & Drop Box */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all ${
          dragActive
            ? 'border-blue-500 bg-blue-50/50 scale-[1.01]'
            : 'border-slate-300 hover:border-slate-400 bg-slate-50/60'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,application/pdf"
          onChange={handleChange}
          className="hidden"
        />
        <div className="flex flex-col items-center">
          <div className="w-12 h-12 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center mb-3">
            <Upload className="w-6 h-6" />
          </div>
          <p className="text-sm font-semibold text-slate-800">
            Click to upload or drag & drop research papers
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Accepts multiple PDF files (Max 50MB per paper)
          </p>
        </div>
      </div>

      {/* Selected Files List */}
      {selectedFiles.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-sm font-semibold text-slate-700">
              Selected Papers ({selectedFiles.length})
            </h4>
            <button
              onClick={() => setSelectedFiles([])}
              className="text-xs text-rose-600 hover:underline"
            >
              Clear all
            </button>
          </div>
          <ul className="divide-y divide-slate-100 max-h-48 overflow-y-auto pr-1">
            {selectedFiles.map((file, idx) => (
              <li key={idx} className="py-2 flex items-center justify-between text-sm">
                <div className="flex items-center space-x-2 truncate">
                  <FileCheck className="w-4 h-4 text-blue-600 shrink-0" />
                  <span className="truncate font-medium text-slate-800">{file.name}</span>
                  <span className="text-xs text-slate-400 shrink-0">({formatFileSize(file.size)})</span>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    removeFile(idx);
                  }}
                  className="text-slate-400 hover:text-rose-500 p-1"
                >
                  <X className="w-4 h-4" />
                </button>
              </li>
            ))}
          </ul>

          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-500">
              PyMuPDF section extraction will start automatically upon upload.
            </span>
            <button
              disabled={uploading}
              onClick={handleUploadSubmit}
              className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-medium text-sm transition shadow-sm disabled:opacity-50"
            >
              {uploading ? `Uploading... (${uploadProgress}%)` : `Upload ${selectedFiles.length} Paper(s)`}
            </button>
          </div>
        </div>
      )}

      {/* Uploading progress bar */}
      {uploading && (
        <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
          <div
            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${uploadProgress}%` }}
          />
        </div>
      )}

      {/* Error Feedback */}
      {errorMessage && (
        <div className="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg flex items-center gap-2 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Success Feedback */}
      {successResults && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm">
          <div className="flex items-center gap-2 font-semibold mb-1">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>Upload complete!</span>
          </div>
          <p className="text-xs text-emerald-600">
            Text, metadata and section headings are being extracted in the background. Each card below updates when its paper is ready.
          </p>
        </div>
      )}
    </div>
  );
}
