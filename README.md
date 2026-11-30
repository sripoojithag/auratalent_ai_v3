# AuraTalent AI 2.0 — Intelligent Resume Screening & Candidate Ranking

**An enterprise-grade recruitment intelligence platform that identifies, screens, and ranks candidates using hybrid pgvector retrieval, Cross-Encoder reranking, multi-agent workflows (LangGraph), and DEI-compliant blind screening.**

---

## Overview

AuraTalent AI is an AI-powered recruitment assistance and candidate discovery platform. It processes candidate resumes, extracts structured candidate information, creates high-dimensional vector embeddings, and performs dual-stage ranking according to job specifications.

The platform combines **PostgreSQL Full-Text Search (BM25)**, **dense pgvector cosine similarity**, **Reciprocal Rank Fusion (RRF)**, and deep **Cross-Encoder reranking**, supplemented by grounded LLM explanations, recruiter copilot assistance, and IR evaluation metrics.

---

## Key Features & New Additions

- **Multi-Format Ingestion:** Extracts text and sections from **PDF**, **Word (.docx)**, and plain text (**TXT**, **Markdown**) documents.
- **DEI Blind Screening Mode:** One-click toggle that anonymizes candidate demographic identifiers (names, contacts, schools, dates) across candidate cards, explanations, and exports to eliminate unconscious hiring bias.
- **Targeted Interview Questions Generator:** Synthesizes technical deep-dives, skill gap verification questions, and behavioral rubrics customized to the candidate's verified background and requisition gaps.
- **Multi-Format Shortlist Export:** Export candidate match reports directly to **CSV**, **Markdown Summaries**, or structured **JSON**.
- **Instant Benchmark Pool Seeding:** A single click (`/api/candidates/seed-demo`) populates PostgreSQL with realistic benchmark candidate profiles and 768-d embeddings for immediate testing.
- **Resilient AI Provider Failover:** Transparent routing between **Google Gemini** and local, air-gapped **Ollama** models (LLaMA 3, nomic-embed-text), with deterministic heuristics when offline.
- **Multi-Agent Recruitment Workflows (LangGraph):** Orchestrates candidate evaluation with human-in-the-loop checkpoints before candidate shortlists are finalized.
- **Automatic Database Initialization:** Automatically provisions tables, HNSW cosine vector indexes, and GIN full-text indexes upon startup.
- **Evaluation Metrics (IR):** Exact calculations for **Precision@K**, **Recall@K**, **Mean Reciprocal Rank (MRR)**, and **NDCG@K**.

---

## System Architecture

```text
                  React 19 Frontend
                         |
                         v
                 Node.js / Express Gateway (Port 3000)
                         |
                         v
                 FastAPI Backend (Port 8081)
                         |
           +-------------+-------------+
           |             |             |
           v             v             v
      Document      AI Provider    Dual Retrieval
      Extraction      Router       & Reranker
    (PDF/DOCX/TXT)  (Gemini/Ollama)  (FTS + pgvector + RRF)
           |             |             |
           +-------------+-------------+
                         |
                         v
               PostgreSQL 16 + pgvector
                         |
                         v
               Cross-Encoder Reranking
             (ms-marco-MiniLM-L-6-v2)
                         |
                         v
               Grounded Explanations &
              Interview Prep Generator
```

---

## Technology Stack

| Component | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, Lucide React, Motion, Recharts |
| **Gateway** | Node.js, Express, `tsx` supervisor proxy |
| **Backend API** | Python 3, FastAPI, Uvicorn, Pydantic v2 |
| **Multi-Agent Orchestration** | LangGraph, LangChain Core |
| **Database & Vector Search** | PostgreSQL 16, `pgvector`, SQLAlchemy 2.0, `psycopg` 3 |
| **Embedding Models** | Google Gemini (`gemini-embedding-2-preview`), Ollama (`nomic-embed-text`) |
| **Cross-Encoder Reranker** | Hugging Face Sentence-Transformers (`cross-encoder/ms-marco-MiniLM-L-6-v2`), PyTorch |
| **Document Processing** | `pypdf`, `python-docx` |
| **DevOps & Containers** | Docker, Docker Compose, Kubernetes |
| **Testing** | Pytest |

---

## Getting Started

### 1. Prerequisites

- Node.js 20+ and npm
- Python 3.10+ (or Docker Compose)
- PostgreSQL with `pgvector` enabled (or use the provided Docker container)

### 2. Configuration

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Set your `GEMINI_API_KEY` (if using Google Gemini) and verify database connection variables.

### 3. Running with Docker Compose (Recommended)

Start the complete application stack (Web gateway, FastAPI, PostgreSQL with pgvector, and Ollama) with one command:

```bash
docker compose up --build
```

Access the UI at `http://localhost:3000`.

### 4. Running Locally for Development

**Frontend & Gateway:**
```bash
npm install
npm run dev
```

**Backend Virtual Environment:**
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # On Windows
pip install -r backend/requirements.txt
```

---

## Core API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/status` | GET | System, database, and embedding service health |
| `/api/resumes/upload` | POST | Multi-format resume ingestion (`.pdf`, `.docx`, `.txt`, `.md`) |
| `/api/candidates/seed-demo` | POST | Populates PostgreSQL with benchmark candidates and embeddings |
| `/api/rank` | POST | Dual-stage hybrid retrieval + Cross-Encoder reranking (`anonymize: true` for DEI) |
| `/api/explain` | POST | Generates evidence-grounded match justification |
| `/api/ranking/interview-questions` | POST | Synthesizes tailored interview questions & evaluation rubrics |
| `/api/ranking/export` | POST | Exports candidate shortlist in CSV, Markdown, or JSON |
| `/api/copilot/chat` | POST | RAG Recruiter Copilot conversational intelligence |
| `/api/agents/workflow/start` | POST | Initiates multi-agent LangGraph screening workflow |
| `/api/analytics/skills` | GET | Technical skill distribution & talent market metrics |

---

## Responsible & Ethical AI

AuraTalent AI is designed to assist recruitment workflows, not replace human judgment.
- **DEI Blind Screening:** Eliminates demographic markers (names, gender cues, addresses, graduation institutions) during candidate discovery.
- **Grounded Evidence:** All AI justifications cite actual database chunk references and verify skills against candidate records, preventing generative hallucinations.
