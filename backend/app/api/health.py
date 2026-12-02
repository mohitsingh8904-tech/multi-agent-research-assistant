"""Health check API endpoint."""
from fastapi import APIRouter
from app.config import settings

router = APIRouter(prefix="/api", tags=["Health"])

@router.get("/health", summary="Service health check")
async def health():
    return {
        "status": "healthy",
        "demo_mode": settings.demo_mode,
        "live_mode": not settings.demo_mode,
        "llm_provider": settings.llm_provider,
        "llm_configured": bool(settings.gemini_api_key) if settings.llm_provider.lower() == "gemini" else settings.llm_provider.lower() == "ollama",
        "search_provider": settings.search_provider,
        "search_configured": {"tavily": settings.tavily_api_key, "brave": settings.brave_api_key, "serper": settings.serper_api_key}.get(settings.search_provider.lower()) is not None and bool({"tavily": settings.tavily_api_key, "brave": settings.brave_api_key, "serper": settings.serper_api_key}.get(settings.search_provider.lower())),
        "news_configured": bool(settings.news_api_key) or bool({"tavily": settings.tavily_api_key, "brave": settings.brave_api_key, "serper": settings.serper_api_key}.get(settings.search_provider.lower())),
        "vector_store": settings.vector_store,
        "app_env": settings.app_env,
    }
