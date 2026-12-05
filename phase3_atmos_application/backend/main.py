"""FastAPI Application for ATMOS Research Platform."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import VISUALIZATIONS_DIR
from .routes import router

app = FastAPI(
    title="ATMOS: Multimodal SAR-Optical Cloud Removal Research Platform",
    description="Scientific evaluation and demonstration platform for Phase 14G research.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure CORS for local development with Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:5176",
        "http://127.0.0.1:5176",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):(517\d|3000)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Router
app.include_router(router)

# Mount static files for ROI comparison visualizations
if VISUALIZATIONS_DIR.is_dir():
    app.mount(
        "/api/visualizations",
        StaticFiles(directory=str(VISUALIZATIONS_DIR)),
        name="visualizations",
    )


@app.get("/")
def read_root():
    """Root endpoint providing metadata and API discovery."""
    return {
        "platform": "ATMOS",
        "description": "Multimodal SAR-Optical Cloud Removal Research Platform",
        "phase": "Phase 14G",
        "status": "online",
        "api_docs": "/docs",
        "health_check": "/api/health",
        "research_summary": "/api/research/summary",
        "rois": "/api/research/rois",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)

