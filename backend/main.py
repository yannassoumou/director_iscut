"""
Director IS-CUT FastAPI application entry point.
Provides unified API for chat, embedding, rerank and health over multiple LLM endpoints.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import api_router
from api.milvus_proxy import router as milvus_proxy_router

app = FastAPI(
    title="Director IS-CUT",
    description="LLM orchestration: unified API for chat, embedding, and rerank across vLLM, llama.cpp, and OpenAI-compatible endpoints.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Real application routes first — Attu catch-all must come last so our
# own /api/v1/* endpoints take priority over the proxy fallback.
app.include_router(api_router)
app.include_router(milvus_proxy_router)


@app.get("/health")
async def root_health():
    """Root-level health check for load balancers and readiness probes."""
    return {"status": "ok"}
