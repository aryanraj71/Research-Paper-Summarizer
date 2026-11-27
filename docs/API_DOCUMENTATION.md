# REST API Documentation

**Application:** Automatic Research Paper Summarization and Report Generation API  
**Base URL:** `http://localhost:8000/api/v1`  
**Interactive Docs:** `http://localhost:8000/docs` (Swagger UI) / `http://localhost:8000/redoc` (ReDoc)  

---

## 1. Health & Status Endpoints

### 1.1 Root Info
- **URL:** `GET /`
- **Description:** Returns API title, version, and documentation link.
- **Response `200 OK`:**
```json
{
  "message": "Automatic Research Paper Summarization & Report Generation API",
  "version": "1.0.0",
  "docs": "/docs",
  "status": "healthy"
}
```

### 1.2 System Health
- **URL:** `GET /health`
- **Description:** Returns real-time health status and active LLM provider.
- **Response `200 OK`:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "llm_provider": "local"
}
```

---

## 2. Research Papers & Upload Endpoints

### 2.1 Upload Research Papers
- **URL:** `POST /api/v1/papers/upload`
- **Content-Type:** `multipart/form-data`
- **Payload:** `files`: List of PDF binary files.
- **Response `200 OK`:**
```json
{
  "uploaded_count": 2,
  "failed_count": 0,
  "papers": [
    {
      "id": "c1f7b029-798c-4f76-bc30-798835058092",
      "filename": "attention_is_all_you_need.pdf",
      "title": "Attention Is All You Need",
      "authors": "Vaswani et al.",
      "year": 2017,
      "word_count": 7820,
      "total_pages": 11,
      "sections_detected": ["Abstract", "Introduction", "Model Architecture", "Results", "Conclusion"]
    }
  ],
  "errors": []
}
```

### 2.2 List Uploaded Papers
- **URL:** `GET /api/v1/papers?skip=0&limit=50`
- **Response `200 OK`:** List of paper metadata objects.

### 2.3 Get Paper Details
- **URL:** `GET /api/v1/papers/{paper_id}`
- **Response `200 OK`:** Complete paper object with detected sections, abstract, and extracted parameters.
- **Response `404 Not Found`:** If paper ID does not exist.

### 2.4 Delete Paper
- **URL:** `DELETE /api/v1/papers/{paper_id}`
- **Response `200 OK`:** `{"message": "Paper deleted successfully", "id": "..."}`

### 2.5 Dashboard Statistics
- **URL:** `GET /api/v1/dashboard/stats`
- **Response `200 OK`:**
```json
{
  "total_papers": 4,
  "processed_papers": 4,
  "total_summaries": 8,
  "total_comparisons": 2,
  "total_reports": 2,
  "recent_papers": [...]
}
```

---

## 3. Summarization Endpoints

### 3.1 TF-IDF Extractive Summarization
- **URL:** `POST /api/v1/summarize/tfidf`
- **Request Body:**
```json
{
  "paper_id": "c1f7b029-798c-4f76-bc30-798835058092",
  "num_sentences": 5,
  "preserve_order": true
}
```
- **Response `200 OK`:**
```json
{
  "id": "e4b6c8d1-9f23-45a1-b8d9-23456789abcd",
  "paper_id": "c1f7b029-798c-4f76-bc30-798835058092",
  "method": "tfidf",
  "model_name": "TF-IDF Extractive Summarizer",
  "summary_text": "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks...",
  "compression_ratio": 84.5,
  "sentence_count": 5,
  "word_count": 142,
  "key_terms": [
    {"term": "attention", "score": 0.421},
    {"term": "transformer", "score": 0.385}
  ],
  "processing_time_sec": 0.08
}
```

### 3.2 TextRank Extractive Summarization
- **URL:** `POST /api/v1/summarize/textrank`
- **Request Body:**
```json
{
  "paper_id": "c1f7b029-798c-4f76-bc30-798835058092",
  "num_sentences": 5,
  "damping_factor": 0.85
}
```

### 3.3 BART Abstractive Summarization
- **URL:** `POST /api/v1/summarize/bart`
- **Request Body:**
```json
{
  "paper_id": "c1f7b029-798c-4f76-bc30-798835058092",
  "max_length": 150,
  "min_length": 40
}
```

### 3.4 T5 Abstractive Summarization
- **URL:** `POST /api/v1/summarize/t5`
- **Request Body:**
```json
{
  "paper_id": "c1f7b029-798c-4f76-bc30-798835058092",
  "max_length": 150,
  "min_length": 40
}
```

### 3.5 Get Paper Summaries
- **URL:** `GET /api/v1/summaries/{paper_id}`
- **Response `200 OK`:** Array of all generated summaries for the specified paper.

---

## 4. Paper Comparison & Semantic Analysis

### 4.1 Run Multi-Paper Comparison
- **URL:** `POST /api/v1/papers/compare`
- **Request Body:**
```json
{
  "paper_ids": ["uuid-paper-1", "uuid-paper-2", "uuid-paper-3"],
  "use_llm": false,
  "n_clusters": 2
}
```
- **Response `200 OK`:**
```json
{
  "comparison_id": "comp-uuid-987",
  "paper_titles": ["Paper 1", "Paper 2", "Paper 3"],
  "similarity_matrix": [
    [1.0, 0.78, 0.62],
    [0.78, 1.0, 0.71],
    [0.62, 0.71, 1.0]
  ],
  "structured_table": {
    "uuid-paper-1": {
      "research_problem": "...",
      "methodology": "...",
      "dataset_used": "...",
      "algorithms_or_models": "...",
      "evaluation_metrics": "...",
      "main_findings": "...",
      "limitations": "...",
      "future_scope": "..."
    }
  },
  "research_gaps": [
    {
      "category": "limitation",
      "title": "Computational Scalability Bounds",
      "description": "...",
      "supporting_papers": ["Paper 1", "Paper 2"],
      "suggested_direction": "..."
    }
  ],
  "clusters": [
    {
      "cluster_id": 0,
      "papers": ["Paper 1", "Paper 2"],
      "dominant_keywords": ["transformer", "attention", "neural"]
    }
  ]
}
```

---

## 5. Report Generation & Download

### 5.1 Generate Research Report
- **URL:** `POST /api/v1/reports/generate`
- **Request Body:**
```json
{
  "title": "Comprehensive Literature Review on Neural Summarization",
  "author": "NLP Research Lab",
  "executive_summary": "Comparative synthesis across deep learning and graph-based models.",
  "paper_ids": ["uuid-paper-1", "uuid-paper-2"],
  "include_comparison": true,
  "include_gaps": true
}
```
- **Response `200 OK`:**
```json
{
  "report_id": "rep-uuid-555",
  "title": "Comprehensive Literature Review on Neural Summarization",
  "status": "completed",
  "pdf_url": "/api/v1/reports/rep-uuid-555/download/pdf",
  "docx_url": "/api/v1/reports/rep-uuid-555/download/docx"
}
```

### 5.2 Download Generated Reports
- **Download PDF:** `GET /api/v1/reports/{report_id}/download/pdf`
- **Download DOCX:** `GET /api/v1/reports/{report_id}/download/docx`
- Returns binary file attachment (`application/pdf` or `application/vnd.openxmlformats-officedocument.wordprocessingml.document`).
