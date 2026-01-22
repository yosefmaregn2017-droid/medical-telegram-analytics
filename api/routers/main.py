"""
Main FastAPI application for Medical Telegram Analytics API.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import reports, channels, search, visual

# Create FastAPI app
app = FastAPI(
    title="Medical Telegram Analytics API",
    description="API for analyzing Ethiopian medical Telegram channels",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(channels.router, prefix="/api/channels", tags=["Channels"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(visual.router, prefix="/api/visual", tags=["Visual Content"])

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Medical Telegram Analytics API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "reports": "/api/reports",
            "channels": "/api/channels",
            "search": "/api/search",
            "visual": "/api/visual"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": "2026-01-19T12:00:00Z"}