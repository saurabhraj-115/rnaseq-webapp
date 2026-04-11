"""In-memory job store and helper utilities."""
import uuid
import os
import tempfile
from typing import Dict, Any, Optional

# Global in-memory store: job_id -> dict
_jobs: Dict[str, Dict[str, Any]] = {}

# Base temp directory for all job outputs
JOBS_BASE_DIR: Optional[str] = None


def init_jobs_dir() -> str:
    """Create (or reuse) a base temp directory for job outputs."""
    global JOBS_BASE_DIR
    if JOBS_BASE_DIR is None or not os.path.isdir(JOBS_BASE_DIR):
        JOBS_BASE_DIR = tempfile.mkdtemp(prefix="rnaseq_jobs_")
    return JOBS_BASE_DIR


def create_job() -> str:
    """Create a new job entry and return its UUID."""
    job_id = str(uuid.uuid4())
    base = init_jobs_dir()
    output_dir = os.path.join(base, job_id)
    os.makedirs(output_dir, exist_ok=True)
    _jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "progress": "Job queued",
        "error": None,
        "output_dir": output_dir,
        "plots": [],   # list of {name, figure}
        "files": [],   # list of {name, url}
    }
    return job_id


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    return _jobs.get(job_id)


def update_job(job_id: str, **kwargs) -> None:
    if job_id in _jobs:
        _jobs[job_id].update(kwargs)


def set_running(job_id: str, progress: str = "Running analysis...") -> None:
    update_job(job_id, status="running", progress=progress)


def set_progress(job_id: str, progress: str) -> None:
    update_job(job_id, progress=progress)


def set_completed(job_id: str, plots: list, files: list) -> None:
    update_job(job_id, status="completed", progress="Analysis complete", plots=plots, files=files)


def set_failed(job_id: str, error: str) -> None:
    update_job(job_id, status="failed", progress="Analysis failed", error=error)
