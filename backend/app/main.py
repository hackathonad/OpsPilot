from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger
from app.database.init_db import init_db
from app.middleware.request_log import RequestLoggingMiddleware
from app.api.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup DB initialization check
    logger.info("Starting up OpsPilot AI Backend...")
    try:
        init_db()
    except Exception as e:
        logger.critical(f"Database initialization failed on startup: {str(e)}")
        
    yield
    
    logger.info("Shutting down OpsPilot AI Backend...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend foundation for OpsPilot AI Operations Platform. Built with FastAPI, SQLAlchemy, and Pydantic.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# CORS configuration for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logging middleware
app.add_middleware(RequestLoggingMiddleware)

# Register custom and global exception handlers
register_exception_handlers(app)

# Include main router
app.include_router(api_router)

@app.get("/health", tags=["Health"])
async def health_check():
    """
    Service health check endpoint.
    """
    return {"status": "healthy", "project": settings.PROJECT_NAME}
