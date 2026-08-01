# Multimodal Hardware Diagnostics RAG Agent

![License](https://img.shields.io/badge/License-MIT-green.svg)
![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Node](https://img.shields.io/badge/Node.js-18+-green.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-2.0-009688.svg)
![Express](https://img.shields.io/badge/Express-4.19-000000.svg)
![Qdrant](https://img.shields.io/badge/Qdrant-Hybrid_Vector_Store-red.svg)
![Gemini](https://img.shields.io/badge/Gemini-2.5_Flash_Vision-purple.svg)

A production-ready, highly responsive, multimodal AI hardware support web application. Built with a Node.js Express API gateway, FastAPI LangGraph backend, FastEmbed hybrid vector search (Dense BAAI/bge + Sparse BM25), and Google Gemini Vision for real-time hardware component inspection.

---

## 🌟 Key Features

1. **Multimodal Input Hub**:
   - Accepts hardware query text alongside image uploads (motherboard PCBs, LED indicators, remote controls, server racks) or documentation attachments.
   - Drag-and-drop file upload with live thumbnail previews and instant remove buttons.

2. **Hybrid RAG Retrieval Canvas**:
   - Combines Dense Semantic Search (`BAAI/bge-small-en-v1.5`) and Sparse Keyword Search (`Qdrant/bm25`) fused via Reciprocal Rank Fusion (RRF) on Qdrant Cloud.
   - Real-time response streaming using Server-Sent Events (SSE) with full Markdown formatting and code snippet highlighting.

3. **Context Inspection Drawer**:
   - Collapsible panel showing Gemini Vision visual insights alongside retrieved document snippets, document titles, page numbers, and RRF relevance scores.

4. **Multi-Document Technician Ingestion Engine**:
   - Ingests multiple PDF manuals, Markdown technical guides, and TXT documentation.
   - Allows dynamic manual uploads straight from the Web UI.

5. **Modern Dark Glassmorphism UI**:
   - Polished dark space aesthetic (`#080c14`), frosted glass accents, glowing cyan/violet accents, crisp typography, and responsive design for Desktop, Tablet, and Mobile.

---

## 📁 Repository Directory Structure

```
multimodal-rag-agent/
├── .env.example                  # Environment configuration template
├── .gitignore                    # Secrets & temp file exclusion rules
├── package.json                  # Root npm scripts runner
├── README.md                     # Comprehensive documentation
├── backend/                      # Python Multimodal RAG Engine
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py               # FastAPI server (/diagnose, /ingest, /documents, /health)
│   │   ├── agent.py              # LangGraph workflow (Vision -> Hybrid Retrieve -> Generator)
│   │   ├── ingest.py             # Multi-document PDF, MD & TXT ingestion engine
│   │   ├── retriever.py          # FastEmbed + Qdrant hybrid RRF search
│   │   ├── vision.py             # Gemini Vision hardware analyzer
│   │   └── qdrant_client.py      # Qdrant collection setup & client manager
│   ├── docs_library/             # Reference hardware technician documentation
│   │   ├── apple_tv_remote.pdf
│   │   ├── motherboard_repair_guide.md
│   │   └── cisco_switch_diagnostics.md
│   └── requirements.txt          # Python backend dependencies
└── server/                       # Node.js Express Gateway & Web App Frontend
    ├── server.js                 # Express server with SSE streaming & API routes
    ├── package.json              # Express dependencies
    └── public/                   # Frontend Web Application
        ├── index.html            # Glassmorphism dark-mode UI layout
        ├── css/
        │   └── styles.css        # Modern design system & micro-animations
        └── js/
            ├── app.js            # Drag-and-drop, UI state & API interaction
            └── sse.js            # SSE stream reader & Markdown parser
```

---

## 🚀 Quick Start Guide (Plug & Play)

### Option A: Docker Deployment (Recommended)

Run the entire system in isolated containers with a single command:

1. Clone repo and copy environment file:
   ```bash
   git clone https://github.com/Ahmad110505/multimodal-rag-agent.git
   cd multimodal-rag-agent
   cp .env.example .env
   ```
2. Add your API keys to `.env` (`GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`).
3. Start the containers:
   ```bash
   docker compose up --build
   ```
4. Access the web interface at **`http://localhost:3000`**!

---

### Option B: Local Native Setup

#### 1. Prerequisites
- Node.js (v18 or higher)
- Python 3.10+
- Qdrant Cloud Cluster (URL & API Key)
- Google Gemini API Key

#### 2. Environment Setup
```bash
git clone https://github.com/Ahmad110505/multimodal-rag-agent.git
cd multimodal-rag-agent
cp .env.example .env
```

Open `.env` and fill in your API credentials:
```env
QDRANT_URL=https://your-cluster-url.cloud.qdrant.io
QDRANT_API_KEY=your_qdrant_api_key
GEMINI_API_KEY=your_gemini_api_key
PORT=3000
PYTHON_BACKEND_URL=http://localhost:8000
```

#### 3. Install Dependencies & Ingest Documentation
```bash
npm install
cd server && npm install && cd ..
pip install -r backend/requirements.txt
npm run ingest
```

#### 4. Launch Application
In Terminal 1 (Python FastAPI Backend):
```bash
npm run dev:backend
```

In Terminal 2 (Node.js Express Server & UI Gateway):
```bash
npm start
```

Open your browser and navigate to: **`http://localhost:3000`**

---

## 🔌 API Endpoints Reference

### Express Node.js Gateway (`http://localhost:3000`)
- `POST /api/query`: Accepts `user_query` (text) and optional `image` (file). Returns diagnostic report and sources.
- `POST /api/stream`: Server-Sent Events (SSE) real-time streaming endpoint.
- `POST /api/upload`: Uploads and ingests a new PDF or Markdown technician manual into Qdrant Cloud.
- `GET /api/documents`: Returns list of indexed manuals and total chunk count.
- `GET /api/health`: System health status for Node.js and Python backend.

---

## 📄 License
This project is licensed under the [MIT License](LICENSE).
