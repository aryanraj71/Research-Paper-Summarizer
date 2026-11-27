# Automatic Research Paper Summarization and Report Generation

> **Academic Capstone Project in Natural Language Processing & Machine Learning**  
> Combining Traditional NLP (TF-IDF, TextRank), Deep Learning (BART, T5), Semantic Embeddings (Sentence-BERT), and Generative AI Fallbacks.

---

## 📌 Project Overview

**Automatic Research Paper Summarization and Report Generation** is a full-stack academic NLP application designed to streamline scientific literature reviews. Researchers can upload multiple academic research papers in PDF format, automatically extract section headings and metadata, generate extractive and abstractive summaries, perform 9-dimensional multi-paper comparative analysis, detect research gaps, and export structured PDF and Word reports.

---

## 🚀 Key Features

1. **Multi-PDF Ingestion & Extraction:**
   - Ingest multiple academic PDFs simultaneously with PyMuPDF.
   - Intelligent section detection: Abstract, Introduction, Related Work, Methodology, Experiments, Results, Conclusion, References.
   - Extracts metadata: Title, Authors, Publication Year, Word Count, and Page Count.
   - Detects scanned PDFs requiring OCR.

2. **Traditional NLP Extractive Summarization:**
   - **TF-IDF Summarizer:** Scored via Scikit-Learn with term frequency-inverse document frequency weights.
   - **TextRank Summarizer:** Graph-based sentence similarity ranking using NetworkX PageRank power iteration ($d = 0.85$).
   - Extraction of salient keywords with their numerical importance weights.

3. **Deep Learning Abstractive Summarization:**
   - **BART:** `facebook/bart-large-cnn` sequence-to-sequence model.
   - **T5:** `t5-base` unified text-to-text transformer.
   - Hierarchical chunking pipeline enabling summarization of lengthy academic papers without truncation artifacts.
   - Lazy model loading and caching to maintain fast startup latency.

4. **Semantic Similarity & Multi-Paper Comparison:**
   - **Sentence-BERT (`all-MiniLM-L6-v2`):** Computes 384-dimensional dense semantic document embeddings.
   - **Cosine Similarity Matrix & Heatmap:** Real-time cross-paper similarity grid.
   - **K-Means Clustering:** Topical clustering of uploaded papers with dominant theme extraction.
   - **9-Dimensional Comparative Table:** Systematically compares:
     1. Research Problem
     2. Research Objectives
     3. Methodology
     4. Dataset Used
     5. Algorithms / Models
     6. Evaluation Metrics
     7. Main Findings
     8. Limitations
     9. Future Scope
   - Hallucination prevention: Displays *"Not found in paper"* for unextracted dimensions.

5. **Research Gap & Limitation Identification:**
   - Aggregates recurring constraints, methodology trade-offs, and contradictory findings.
   - Explicitly qualified as *"Potential research gaps within the uploaded papers"*.

6. **Publication-Quality Report Generation:**
   - Generates formatted **PDF** documents via ReportLab.
   - Generates editable **DOCX** files via `python-docx`.

---

## 🏗️ Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.10+, FastAPI, Uvicorn, SQLAlchemy, SQLite, Pydantic v2 |
| **Traditional NLP** | NLTK, spaCy, Scikit-Learn (TF-IDF), NetworkX (PageRank Graph) |
| **Deep Learning** | PyTorch, Hugging Face Transformers (`bart-large-cnn`, `t5-base`) |
| **Semantic AI** | Sentence-Transformers (`all-MiniLM-L6-v2`), Scikit-Learn KMeans |
| **LLM Integration** | LangChain with Google Gemini / Groq API support & Local NLP fallback |
| **Document Processing**| PyMuPDF (fitz), ReportLab (PDF), python-docx (DOCX) |
| **Frontend** | React 18, Vite, Tailwind CSS, Lucide Icons, Axios |

---

## 📂 Project Structure

```
research-paper-summarizer/
│
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI application entrypoint
│   │   ├── config.py                # Pydantic environment configuration
│   │   ├── database.py              # SQLite & SQLAlchemy engine setup
│   │   ├── api/
│   │   │   ├── dependencies.py      # Dependency injection singletons
│   │   │   └── routes/
│   │   │       ├── upload.py        # PDF upload & repository endpoints
│   │   │       ├── summarize.py     # TF-IDF, TextRank, BART, T5 endpoints
│   │   │       ├── compare.py       # Comparison, SBERT matrix & gap endpoints
│   │   │       └── report.py        # Report generation & download endpoints
│   │   ├── services/
│   │   │   ├── pdf_extractor.py     # PyMuPDF section parsing & metadata
│   │   │   ├── text_preprocessor.py # Cleaning, tokenization & lemmatization
│   │   │   ├── extractive_summarizer.py # TF-IDF & TextRank algorithms
│   │   │   ├── abstractive_summarizer.py# BART & T5 transformer pipelines
│   │   │   ├── semantic_analyzer.py # Sentence-BERT embeddings & KMeans
│   │   │   ├── paper_comparator.py  # 9-dimensional comparative extraction
│   │   │   ├── research_gap_analyzer.py # Limitation & gap synthesis
│   │   │   ├── llm_service.py       # LangChain / Gemini / Groq / Fallback
│   │   │   └── report_generator.py  # ReportLab PDF & python-docx export
│   │   ├── models/
│   │   │   ├── database_models.py   # SQLAlchemy ORM models
│   │   │   └── schemas.py           # Pydantic v2 request/response schemas
│   │   └── utils/
│   │       ├── file_validator.py    # PDF magic byte validation & sanitization
│   │       └── text_utils.py        # Chunking & text cleaning utilities
│   ├── tests/                       # 27 comprehensive unit & API test cases
│   ├── requirements.txt             # Python dependency manifest
│   └── .env.example                 # Environment configuration template
│
├── frontend/
│   ├── public/                      # Static assets
│   ├── src/
│   │   ├── components/              # Reusable UI components
│   │   ├── pages/                   # Dashboard, Upload, Summaries, Comparison, Gaps, Reports
│   │   ├── services/api.js          # Centralized Axios API client
│   │   ├── utils/formatters.js      # Number and timestamp formatters
│   │   ├── App.jsx                  # Main application orchestrator
│   │   └── main.jsx                 # React root DOM mount
│   ├── package.json                 # Node.js dependencies
│   └── vite.config.js               # Vite build configuration & API proxy
│
├── sample_papers/                   # 4 pre-generated academic PDF papers
├── generated_reports/               # Output folder for generated PDF & Word reports
├── docs/                            # In-depth architectural & theoretical documentation
├── start_project.bat                # Windows one-click launcher
└── README.md
```

---

## ⚡ Quick Start Guide

### Prerequisites
- **Python 3.10+** (Tested on Python 3.10, 3.11, 3.12, 3.13)
- **Node.js 18+** & npm

### Method 1: One-Click Windows Launcher
Double-click `start_project.bat` or run from PowerShell / Command Prompt:
```bat
start_project.bat
```
The script will verify Python and Node.js installations, start the FastAPI backend server on `http://localhost:8000`, launch the React Vite dev server on `http://localhost:5173`, and open the application in your browser.

---

### Method 2: Manual Terminal Execution

#### 1. Backend Setup
```bash
cd backend

# Create and activate virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate       # On Windows
# source venv/bin/activate  # On macOS/Linux

# Install dependencies
pip install -r requirements.txt

# (Optional) Configure environment variables
copy .env.example .env

# Run FastAPI backend server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Backend API will be available at: `http://localhost:8000`  
Swagger Documentation: `http://localhost:8000/docs`

#### 2. Frontend Setup
In a new terminal window:
```bash
cd frontend

# Install Node dependencies
npm install

# Start Vite development server
npm run dev
```
Frontend will be running at: `http://localhost:5173`

---

## 🧪 Running the Test Suite

The backend contains 27 comprehensive automated tests covering PDF extraction, text preprocessing, TF-IDF, TextRank, 9-dimensional comparisons, research gap detection, ReportLab export, and FastAPI route handlers.

```bash
cd backend
pytest -v
```

---

## 📄 Sample Papers (Real, Open-Access)

`sample_papers/` contains 9 real published papers in two sets.

**`same_topic_text_summarization/`** — 5 papers on one topic, for the comparison, similarity and research-gap features:
1. `1_textrank_2004.pdf`: *"TextRank: Bringing Order into Texts"* (Mihalcea & Tarau, EMNLP 2004 — ACL Anthology)
2. `2_pointer_generator_networks_2017.pdf`: *"Get To The Point: Summarization with Pointer-Generator Networks"* (See et al., ACL 2017 — ACL Anthology)
3. `3_bertsum_pretrained_encoders_2019.pdf`: *"Text Summarization with Pretrained Encoders"* (Liu & Lapata, EMNLP 2019 — ACL Anthology)
4. `4_bart_2019.pdf`: *"BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension"* (Lewis et al. — arXiv 1910.13461)
5. `5_pegasus_2020.pdf`: *"PEGASUS: Pre-training with Extracted Gap-sentences for Abstractive Summarization"* (Zhang et al., ICML 2020 — PMLR)

**`different_topics/`** — 4 papers on four different topics:
1. `computer_vision_resnet_2016.pdf`: *"Deep Residual Learning for Image Recognition"* (He et al., CVPR 2016 — CVF Open Access)
2. `reinforcement_learning_dqn_atari_2013.pdf`: *"Playing Atari with Deep Reinforcement Learning"* (Mnih et al. — arXiv 1312.5602)
3. `generative_models_gan_2014.pdf`: *"Generative Adversarial Nets"* (Goodfellow et al. — arXiv 1406.2661)
4. `federated_learning_fedavg_2017.pdf`: *"Communication-Efficient Learning of Deep Networks from Decentralized Data"* (McMahan et al., AISTATS 2017 — PMLR)

Upload a set via the **Upload Papers** page to test the summarization, comparison matrix, and report generation pipeline.

---

## 📝 Section-wise Summaries, Accuracy Scores & Side-by-Side Comparison

**Sections.** Each paper is split into its own sections (Introduction, Method, Experiments, Conclusion, …) by `backend/app/services/section_parser.py`, using PyMuPDF layout data: two-column pages are read left column first, the top-level headings are found from their font size and weight, and subsections are folded into their parent section. Footnotes, captions, table cells, equations, page numbers, citations, acknowledgements and the reference list are removed.

**Summaries.** Every model (TF-IDF, TextRank, BART, T5) returns:
- an **Overview** about as long as the paper's own abstract, and
- a **summary of every section**, with no fixed word limit: each section gets space in proportion to its length, spread across its subsections.

The **Detail** setting (Brief / Standard / Detailed) sets how much of each section is kept; Standard gives roughly 500–900 words for a 10-page paper. Long summaries show the first 150 words with a **Show more** button.

BART and T5 output passes a faithfulness check: a generated sentence is dropped if most of its key words do not occur in the text it summarizes, or if it contains news-reporting phrases ("he said", "CNN") that these news-trained models sometimes invent.

**Accuracy.** The overview is scored with ROUGE-1, ROUGE-2 and ROUGE-L (F1, 0–1, higher is better) against the paper's abstract, which the models never see (`backend/app/services/summary_evaluator.py`). ROUGE is the standard automatic proxy for summary quality, not a true accuracy percentage.

**Compare Summaries page.** Lists every summarized paper. Pick a paper and two or more models: the summaries appear in side-by-side columns with a score table. Each column has a **PDF** button; **Download comparison PDF** lines the models up section by section.

**Optional GROBID.** Set `GROBID_URL` in `backend/.env` (for example `http://localhost:8070`) to use a running [GROBID](https://github.com/kermitt2/grobid) server for section detection; the built-in layout parser is used whenever it is not set or not reachable. GROBID needs Docker or Linux; it does not run natively on Windows.

**Speed.** TF-IDF and TextRank take a few seconds. BART (`facebook/bart-large-cnn`) and T5 (`t5-base`) run on the CPU and summarize every section in turn, so they take several minutes per paper. Only one of them is kept in memory at a time. Model files (~2.4 GB) are downloaded once to `backend/model_cache/` (set `MODEL_CACHE_DIR` or `HF_HOME` to change this).

---

## 🔑 Optional LLM Integration

The application operates locally without external API dependencies. If you wish to enable Google Gemini or Groq synthesis:

1. Open `backend/.env` (or copy from `.env.example`).
2. Set `LLM_PROVIDER=gemini` or `LLM_PROVIDER=groq`.
3. Provide your API key:
   ```env
   GEMINI_API_KEY="your-gemini-api-key"
   # or
   GROQ_API_KEY="your-groq-api-key"
   ```
4. Restart the backend server.
#   R e s e a r c h - P a p e r - S u m m a r i z e r  
 