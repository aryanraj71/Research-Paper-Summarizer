# System Architecture & Technical Design

**Project:** Automatic Research Paper Summarization and Report Generation  
**Document:** System Architecture & Design Specification  

---

## 1. High-Level Architecture Overview

The system follows a modern decoupled client-server architecture:
- **Frontend Presentation Layer:** Built with React 18, Vite, Tailwind CSS, and Lucide Icons. Provides real-time interactive upload, multi-model summarization, 9-dimensional comparative analysis, and similarity heatmaps.
- **API & Orchestration Layer:** FastAPI ASGI server providing asynchronous and multi-threaded endpoints, background task workers, and request validation via Pydantic v2.
- **NLP & Deep Learning Services Layer:** Modular Python services encapsulating PyMuPDF extraction, NLTK/spaCy preprocessing, Scikit-Learn TF-IDF, NetworkX TextRank, Hugging Face Transformers (BART/T5), and Sentence-BERT.
- **Persistence Layer:** SQLite relational database managed via SQLAlchemy ORM, storing paper metadata, generated summaries, comparative results, and report archives.

---

## 2. Mermaid System Architecture Diagram

```mermaid
flowchart TD
    subgraph Client ["Frontend (React + Vite + Tailwind CSS)"]
        UI_Dash["Dashboard Page"]
        UI_Upload["Upload & Library"]
        UI_Summ["Summaries Page"]
        UI_Comp["Comparison & Matrix"]
        UI_Gaps["Research Gaps Page"]
        UI_Rep["Reports & Export"]
        API_Client["Centralized Axios API Client"]
    end

    subgraph API ["Backend API (FastAPI / Uvicorn)"]
        R_Upload["/api/v1/papers/upload"]
        R_Summ["/api/v1/summarize/*"]
        R_Comp["/api/v1/papers/compare"]
        R_Rep["/api/v1/reports/*"]
    end

    subgraph Services ["NLP & AI Services Layer"]
        PDF["PDF Extractor (PyMuPDF)"]
        PRE["Text Preprocessor (NLTK)"]
        TFIDF["Extractive TF-IDF (Scikit-Learn)"]
        TRANK["Extractive TextRank (NetworkX PageRank)"]
        BART["Abstractive BART (facebook/bart-large-cnn)"]
        T5["Abstractive T5 (t5-base)"]
        SBERT["Semantic Analyzer (all-MiniLM-L6-v2)"]
        COMP["Paper Comparator (9 Dimensions)"]
        GAPS["Research Gap Analyzer"]
        REP["Report Generator (ReportLab & docx)"]
    end

    subgraph Storage ["Storage & Database"]
        DB[("SQLite Database\n(research_papers.db)")]
        Disk_Uploads["storage/uploaded_papers/"]
        Disk_Reports["storage/reports/"]
    end

    Client -->|HTTP / JSON| API
    R_Upload --> PDF
    PDF --> PRE
    PRE --> DB
    PDF --> Disk_Uploads

    R_Summ --> TFIDF
    R_Summ --> TRANK
    R_Summ --> BART
    R_Summ --> T5

    R_Comp --> SBERT
    R_Comp --> COMP
    R_Comp --> GAPS

    R_Rep --> REP
    REP --> Disk_Reports

    Services --> DB
```

---

## 3. End-to-End Data Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor User as Researcher
    participant FE as React Frontend
    participant API as FastAPI Backend
    participant Ext as PDFExtractor
    participant NLP as NLPEngine
    participant DB as SQLite DB
    participant Rep as ReportGenerator

    User->>FE: Uploads Research Papers (PDF)
    FE->>API: POST /api/v1/papers/upload (multipart)
    API->>Ext: Validate & Extract Text, Headings & Metadata
    Ext-->>API: Extracted Sections & Word Counts
    API->>DB: Save ResearchPaper Records
    API-->>FE: Return Paper Metadata List

    User->>FE: Request Summarization (TF-IDF / TextRank / BART / T5)
    FE->>API: POST /api/v1/summarize/{method}
    API->>NLP: Execute Algorithm with Hierarchical Chunking
    NLP-->>API: Generated Summary & Key Metrics
    API->>DB: Save Summary Record
    API-->>FE: Display SummaryCard with Metrics

    User->>FE: Select Multiple Papers & Click Compare
    FE->>API: POST /api/v1/papers/compare
    API->>NLP: Sentence-BERT Cosine Matrix + 9D Matrix
    NLP-->>API: Similarity Heatmap + Gaps + Clusters
    API-->>FE: Render SimilarityChart & ComparisonTable

    User->>FE: Click Generate Report
    FE->>API: POST /api/v1/reports/generate
    API->>Rep: Generate PDF (ReportLab) & DOCX (python-docx)
    Rep-->>API: Generated File Paths
    API-->>FE: Report Ready for Direct Download
    User->>FE: Download PDF / DOCX
```

---

## 4. Database Schema (SQLAlchemy Models)

### 4.1 `ResearchPaper` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | Primary Key | UUID4 Unique Identifier |
| `filename` | VARCHAR(255) | Not Null | Sanitized original filename |
| `file_path` | VARCHAR(512) | Not Null | Local disk storage path |
| `file_size` | INTEGER | Not Null | File size in bytes |
| `title` | VARCHAR(512) | Nullable | Extracted research title |
| `authors` | VARCHAR(512) | Nullable | Extracted author list |
| `year` | INTEGER | Nullable | Extracted publication year |
| `abstract` | TEXT | Nullable | Extracted abstract text |
| `full_text` | TEXT | Not Null | Complete extracted text |
| `sections` | JSON | Nullable | Detected section dictionary |
| `word_count` | INTEGER | Default 0 | Total word count |
| `total_pages` | INTEGER | Default 1 | Total PDF page count |
| `is_scanned` | BOOLEAN | Default False | True if PDF contains no selectable text |
| `comparison_metrics` | JSON | Nullable | 9-dimensional parsed parameters |
| `created_at` | DATETIME | Default UTC | Creation timestamp |

### 4.2 `Summary` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | Primary Key | UUID4 Unique Identifier |
| `paper_id` | VARCHAR(36) | Foreign Key | References `research_papers.id` |
| `method` | VARCHAR(50) | Not Null | tfidf, textrank, bart, t5 |
| `model_name` | VARCHAR(100) | Not Null | Specific model checkpoint name |
| `summary_text` | TEXT | Not Null | Synthesized summary text |
| `compression_ratio` | FLOAT | Nullable | Percentage reduction |
| `sentence_count` | INTEGER | Nullable | Extracted sentence count |
| `word_count` | INTEGER | Nullable | Summary word count |
| `key_terms` | JSON | Nullable | Extracted salient keywords/scores |
| `processing_time_sec` | FLOAT | Nullable | Algorithm latency in seconds |
| `created_at` | DATETIME | Default UTC | Generation timestamp |

### 4.3 `Comparison` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | Primary Key | UUID4 Unique Identifier |
| `paper_ids` | JSON | Not Null | List of compared paper UUIDs |
| `similarity_matrix` | JSON | Not Null | Cosine similarity float 2D array |
| `structured_table` | JSON | Not Null | 9-dimensional comparison object |
| `research_gaps` | JSON | Nullable | Synthesized research gaps |
| `clusters` | JSON | Nullable | K-Means clustering output |
| `created_at` | DATETIME | Default UTC | Comparison timestamp |

### 4.4 `Report` Table
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | VARCHAR(36) | Primary Key | UUID4 Unique Identifier |
| `title` | VARCHAR(255) | Not Null | Report title |
| `author` | VARCHAR(255) | Nullable | Author or research group |
| `paper_ids` | JSON | Not Null | Included paper IDs |
| `status` | VARCHAR(50) | Default 'completed' | Generation status |
| `file_path_pdf` | VARCHAR(512) | Nullable | Absolute path to generated PDF |
| `file_path_docx` | VARCHAR(512) | Nullable | Absolute path to generated DOCX |
| `created_at` | DATETIME | Default UTC | Creation timestamp |
