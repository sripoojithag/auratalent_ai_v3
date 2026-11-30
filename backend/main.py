from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import init_db
from backend.routers import (
    status,
    resumes,
    ranking,
    evaluation,
    providers,
    copilot,
    agents,
    analytics,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables and pgvector extension on startup
    try:
        init_res = init_db()
        print(f"[AuraTalent AI Backend] DB Init: {init_res.get('messages', [])}")
    except Exception as e:
        print(f"[AuraTalent AI Backend] Note on DB Init: {e}")
    yield


app = FastAPI(
    title="AuraTalent AI 2.0 Backend",
    version="2.0.0",
    description="Intelligent Recruitment Intelligence Platform with LangGraph, Cross-Encoder, Hybrid pgvector, and Copilot",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(status.router)
app.include_router(resumes.router)
app.include_router(ranking.router)
app.include_router(evaluation.router)
app.include_router(providers.router)
app.include_router(copilot.router)
app.include_router(agents.router)
app.include_router(analytics.router)
