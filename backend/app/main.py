"""
FastAPI application entry point.

In production, the built React app is served as static files from ./static/.
"""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .jobs import init_jobs_dir
from .routers import adlib, jobs, strf

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s – %(message)s")
logger = logging.getLogger(__name__)

STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    jobs_dir = init_jobs_dir()
    logger.info("Job output directory: %s", jobs_dir)
    yield
    # Shutdown (nothing to clean up in-process)


app = FastAPI(
    title="RNA-seq Analysis Platform",
    version="1.0.0",
    description="Backend API for Adlib and ST vs RF RNA-seq analysis pipelines.",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS – allow all origins (restrict in production as needed)
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# API routers
# ---------------------------------------------------------------------------
app.include_router(adlib.router)
app.include_router(strf.router)
app.include_router(jobs.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Serve React SPA (only when the static build exists)
# ---------------------------------------------------------------------------
_static_exists = os.path.isdir(STATIC_DIR) and os.path.isfile(
    os.path.join(STATIC_DIR, "index.html")
)

if _static_exists:
    # Mount assets (JS/CSS/images) at /assets
    assets_dir = os.path.join(STATIC_DIR, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_catch_all(request: Request, full_path: str):
        """Return index.html for all non-API routes (SPA client-side routing)."""
        # Don't intercept API routes
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        index = os.path.join(STATIC_DIR, "index.html")
        return FileResponse(index)
else:
    logger.warning(
        "Static build not found at %s – frontend will not be served. "
        "Run `npm run build` inside frontend/ first.",
        STATIC_DIR,
    )

    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": "RNA-seq Analysis Platform API. Frontend not built yet."}
