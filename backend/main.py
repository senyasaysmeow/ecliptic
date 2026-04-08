"""
FastAPI main application entry point.
"""

import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import HOST, PORT, UPLOADS_DIR, FRONTEND_DIR
from .database import db
from .vectordb import vectordb
from .embeddings import embedding_model
from .routes import upload, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    print("Starting Ecliptic...")

    # Load CLIP model (this may take a moment on first run)
    embedding_model.load()

    # Initialize databases
    await db.connect()
    vectordb.initialize()

    print("Ecliptic is ready!")
    print(f"Open http://{HOST}:{PORT} in your browser")

    yield

    # Shutdown
    print("Shutting down Ecliptic...")
    await db.disconnect()


# Create FastAPI app
app = FastAPI(
    title="Ecliptic",
    description="A private photo gallery with semantic search powered by CLIP",
    version="0.1.0",
    lifespan=lifespan,
)

# Include routers
app.include_router(upload.router)
app.include_router(search.router)

# Mount static file directories
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Mount frontend static files if directory exists
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def serve_frontend():
    """Serve the main frontend HTML file."""
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)

    # Fallback response if frontend isn't built yet
    return {
        "message": "Ecliptic API",
        "docs": "/docs",
        "note": "Frontend not found. Place index.html in frontend/ directory.",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "photos_count": await db.count_photos(),
        "embeddings_count": vectordb.count(),
    }


def run():
    """Run the server (used by CLI entry point)."""
    uvicorn.run(
        "backend.main:app",
        host=HOST,
        port=PORT,
        reload=True,
    )


if __name__ == "__main__":
    run()
