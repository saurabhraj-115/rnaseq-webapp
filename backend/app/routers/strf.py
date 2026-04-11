"""Router: /api/strf"""
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from typing import List

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from ..jobs import create_job, get_job, set_completed, set_failed, set_running
from ..models import STRFParams

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/strf", tags=["strf"])


def _run_strf_job(job_id: str, files_dict: dict, params: STRFParams):
    """Background task: execute ST vs RF pipeline."""
    try:
        set_running(job_id, "Starting ST vs RF analysis…")
        job = get_job(job_id)
        output_dir = job["output_dir"]

        from ..analysis.strf import run_strf_analysis

        plots, output_files = run_strf_analysis(files_dict, params, job_id, output_dir)
        set_completed(job_id, plots, output_files)
    except Exception as exc:
        logger.exception("STRF job %s failed", job_id)
        set_failed(job_id, str(exc))
    finally:
        upload_dir = files_dict.get("_upload_dir")
        if upload_dir and os.path.isdir(upload_dir):
            shutil.rmtree(upload_dir, ignore_errors=True)


@router.post("/submit")
async def submit_strf(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    file_keys: str = Form(...),
    params_json: str = Form("{}"),
):
    """
    Accepts multipart upload:
      - files: list of CSV files
      - file_keys: JSON array of sample names
      - params_json: JSON-encoded STRFParams overrides
    Returns {job_id}
    """
    try:
        params_dict = json.loads(params_json)
        params = STRFParams(**params_dict)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid params: {exc}")

    try:
        keys: List[str] = json.loads(file_keys)
    except Exception:
        raise HTTPException(status_code=422, detail="file_keys must be a JSON array of strings")

    if len(files) != len(keys):
        raise HTTPException(
            status_code=422,
            detail=f"Number of files ({len(files)}) does not match number of keys ({len(keys)})",
        )

    upload_dir = tempfile.mkdtemp(prefix="strf_upload_")
    files_dict: dict = {"_upload_dir": upload_dir}
    for key, upload in zip(keys, files):
        dest = os.path.join(upload_dir, f"{key}.csv")
        with open(dest, "wb") as fh:
            content = await upload.read()
            fh.write(content)
        files_dict[key] = dest

    job_id = create_job()
    background_tasks.add_task(_run_strf_job, job_id, files_dict, params)
    return {"job_id": job_id}
