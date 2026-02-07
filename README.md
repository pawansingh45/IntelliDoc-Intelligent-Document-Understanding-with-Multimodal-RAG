# IntelliDoc - Intelligent Document Understanding with Multimodal RAG

<div align="center">

![IntelliDoc Logo](https://img.shields.io/badge/IntelliDoc-AI%20Document%20Intelligence-8B5CF6?style=for-the-badge&logo=files&logoColor=white)

**A production-grade document understanding system powered by Multimodal RAG**

[Features](#-features) • [Quick Start](#-quick-start) • [Interface](#-interface) • [Architecture](#-architecture) • [API Reference](#-api-reference)

</div>

---

## Features

- **Multi-format Support** - Upload PDFs, DOCX, and images (PNG, JPG, TIFF)
- **OCR & Layout Detection** - Extract text from scanned documents using Tesseract
- **Semantic Search** - Find relevant content using state-of-the-art embeddings
- **Conversational Q&A** - Ask questions with follow-up support
- **Source Citations** - Every answer includes page-level references
- **Single Page Interface** - Modern, full-screen non-scrollable UI for immersive experience
- **100% Local** - All processing happens on your machine using Hugging Face models

---

## Interface

The application features a **Single Page Layout** designed for efficiency:

- **Full Screen Experience**: No page scrolling; the app fits perfectly in your window.
- **Split View**:
  - **Left Panel**: Manage your documents (Upload, List, Delete)
  - **Right Panel**: Chat interface with streaming responses
- **Dark/Light Mode**: Toggle themes instantly

![IntelliDoc Interface](assets/app-preview.png)

---

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- Tesseract OCR (for scanned documents)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config
copy .env.example .env  # Windows
# cp .env.example .env  # macOS/Linux

# Start the server
uvicorn app.main:app --reload --port 8000
```

> **Note**: First startup will download ML models (~2GB). This only happens once.

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js)                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  Document   │  │  Document   │  │    Chat Interface       │  │
│  │   Upload    │  │    List     │  │  (Streaming Responses)  │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                           │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                     RAG Pipeline                             │ │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌───────────────┐  │ │
│  │  │Document │→ │Chunking │→ │Embedding│→ │  FAISS Index  │  │ │
│  │  │Processor│  │ Service │  │ Service │  │ (Vector Store)│  │ │
│  │  └─────────┘  └─────────┘  └─────────┘  └───────────────┘  │ │
│  │       ↓                                        ↓            │ │
│  │  ┌─────────┐                           ┌─────────────┐     │ │
│  │  │   OCR   │       Query → Retriever → │ LLM Generator│ → Answer │
│  │  │ Service │                           │ (Flan-T5)    │     │ │
│  │  └─────────┘                           └─────────────┘     │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Models Used (Hugging Face)

| Component | Model | Purpose |
|-----------|-------|---------|
| Text Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Semantic search |
| Image Embeddings | `openai/clip-vit-base-patch32` | Multimodal search |
| Generation | `google/flan-t5-base` | Answer generation |
| Document OCR | `Tesseract` / `Donut` (optional) | Text extraction |

---

## Project Structure

```
RAG Project/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Settings management
│   │   ├── routers/             # API endpoints
│   │   │   ├── upload.py        # Document upload
│   │   │   ├── query.py         # Q&A endpoints
│   │   │   └── documents.py     # Document management
│   │   ├── services/            # Core services
│   │   │   ├── document_processor.py
│   │   │   ├── ocr_service.py
│   │   │   ├── chunking_service.py
│   │   │   └── embedding_service.py
│   │   ├── rag/                 # RAG pipeline
│   │   │   ├── vector_store.py
│   │   │   ├── retriever.py
│   │   │   ├── generator.py
│   │   │   └── pipeline.py
│   │   ├── models/              # Pydantic schemas
│   │   └── utils/               # Utilities
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── app/                 # Next.js pages
    │   ├── components/          # React components
    │   │   ├── ui/              # Base UI components
    │   │   ├── Header.tsx
    │   │   ├── DocumentUpload.tsx
    │   │   ├── DocumentList.tsx
    │   │   ├── ChatInterface.tsx
    │   │   ├── ChatMessage.tsx
    │   │   └── SourceCitation.tsx
    │   ├── services/            # API client
    │   └── lib/                 # Utilities
    └── package.json
```


## Requirements

### System Requirements
- **RAM**: 16GB+ recommended (models are loaded into memory)
- **Storage**: 5GB+ for models and documents
- **GPU**: Optional (CPU works fine, GPU speeds up inference)

### Installing Tesseract (for OCR)

**Windows:**
1. Download from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)
2. Install to `C:\Program Files\Tesseract-OCR`
3. Update `TESSERACT_PATH` in `.env` if different

**macOS:**
```bash
brew install tesseract
```

**Ubuntu/Debian:**
```bash
sudo apt-get install tesseract-ocr
```

---

## Usage Tips

1. **Upload Quality**: For best OCR results, upload clear, high-resolution scans
2. **Specific Questions**: More specific questions yield more accurate answers
3. **Document Selection**: Select specific documents to focus the search
4. **Follow-ups**: Use the chat for follow-up questions about previous answers

---

## Development

### Running Tests
```bash
cd backend
pytest tests/ -v
```

### Building for Production
```bash
# Frontend
cd frontend
npm run build

# Backend
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```


<div align="center">

**Built with love using Hugging Face, FastAPI, and Next.js**

</div>
