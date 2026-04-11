"""Router: /api/jobs"""
from __future__ import annotations

import logging
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..jobs import get_job

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("/{job_id}/status")
def job_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "job_id": job["job_id"],
        "status": job["status"],
        "progress": job["progress"],
        "error": job.get("error"),
    }


@router.get("/{job_id}/results")
def job_results(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail=f"Job is not completed (status: {job['status']})")
    return {
        "plots": job.get("plots", []),
        "files": job.get("files", []),
    }


@router.get("/{job_id}/files/{filename}")
def download_file(job_id: str, filename: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Sanitise filename to prevent path traversal
    safe_name = os.path.basename(filename)
    file_path = os.path.join(job["output_dir"], safe_name)

    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {safe_name}")

    media_type = "text/csv" if safe_name.endswith(".csv") else "application/octet-stream"
    return FileResponse(file_path, media_type=media_type, filename=safe_name)
