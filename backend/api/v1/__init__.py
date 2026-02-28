from fastapi import APIRouter

from .chat_endpoint import router as chat_router
from .embedding_endpoint import router as embedding_router
from .endpoints_management import router as endpoints_router
from .health_endpoint import router as health_router
from .ingest_endpoint import router as ingest_router
from .media_endpoint import router as media_router
from .rerank_endpoint import router as rerank_router

router = APIRouter()
router.include_router(chat_router, prefix="/chat", tags=["chat"])
router.include_router(embedding_router, prefix="/embedding", tags=["embedding"])
router.include_router(rerank_router, prefix="/rerank", tags=["rerank"])
router.include_router(health_router, prefix="/health", tags=["health"])
router.include_router(endpoints_router, prefix="/endpoints", tags=["endpoints"])
router.include_router(ingest_router, prefix="/ingest", tags=["ingest"])
router.include_router(media_router, prefix="/media", tags=["media"])

__all__ = ["router"]
