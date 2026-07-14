"""Main FastAPI application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from app.core.config import settings
from app.api.v1 import api_router


# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format=settings.LOG_FORMAT,
    level=settings.LOG_LEVEL,
    colorize=True,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # Initialize RAG services
    try:
        from app.services import (
            get_embedding_service,
            get_qdrant_service,
            get_ollama_service,
            get_rag_service,
        )

        logger.info("Initializing RAG services...")

        # Initialize embedding model
        embedding_service = get_embedding_service()
        logger.info(f"✓ Embedding service ready (model: {embedding_service.model_name})")

        # Initialize Qdrant connection and collection
        qdrant_service = get_qdrant_service()
        logger.info("✓ Qdrant service ready")

        # Test Ollama connection
        ollama_service = get_ollama_service()
        ollama_healthy = await ollama_service.check_health()
        if ollama_healthy:
            logger.info(f"✓ Ollama service ready (model: {ollama_service.model})")
        else:
            logger.warning("⚠ Ollama service not available")

        # Initialize main RAG service
        rag_service = get_rag_service()
        logger.info("✓ RAG service ready")

        logger.info("🚀 All services initialized successfully!")

    except Exception as e:
        logger.error(f"Error initializing services: {e}")
        logger.warning("Application will start but some features may not work")

    yield

    # Shutdown
    logger.info("Shutting down application")

    # Cleanup
    try:
        ollama_service = get_ollama_service()
        await ollama_service.close()
        logger.info("✓ Services cleaned up")
    except:
        pass


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Privacy-first RAG platform that runs entirely in your AWS account",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/health/detailed", tags=["Health"])
async def detailed_health_check():
    """Detailed health check with component status."""
    from app.services import get_rag_service
    from app.core.database import engine

    components = {}

    # Check database
    try:
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        components["database"] = "healthy"
    except Exception as e:
        components["database"] = f"unhealthy: {str(e)}"

    # Check RAG services
    try:
        rag_service = get_rag_service()
        rag_health = await rag_service.health_check()
        components["embedding"] = "healthy" if rag_health["embedding"] else "unhealthy"
        components["qdrant"] = "healthy" if rag_health["qdrant"] else "unhealthy"
        components["ollama"] = "healthy" if rag_health["ollama"] else "unhealthy"
    except Exception as e:
        components["embedding"] = f"error: {str(e)}"
        components["qdrant"] = f"error: {str(e)}"
        components["ollama"] = f"error: {str(e)}"

    # Overall status
    all_healthy = all(status == "healthy" for status in components.values())

    return {
        "status": "healthy" if all_healthy else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "components": components,
    }


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
