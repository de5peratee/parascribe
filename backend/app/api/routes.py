from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Job, JobStatus, Segment
from ..schemas import JobCreated, JobRead, SegmentRead, TranscriptRead
from ..services import pipeline
from ..services.exporter import export as export_transcript
from ..workers.tasks import process_job

router = APIRouter(prefix="/api")

MEDIA_TYPES = {
    "srt": "application/x-subrip; charset=utf-8",
    "vtt": "text/vtt; charset=utf-8",
    "txt": "text/plain; charset=utf-8",
    "json": "application/json; charset=utf-8",
}


def _save_upload(file: UploadFile, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    try:
        with destination.open("wb") as output:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"file exceeds {settings.max_upload_mb} MB",
                    )
                output.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/jobs", response_model=JobCreated, status_code=201)
async def create_job(
    file: UploadFile = File(...),
    language: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> Job:
    filename = Path(file.filename or "upload").name
    suffix = Path(filename).suffix.lower()
    if suffix not in settings.allowed_extensions_set:
        allowed = ", ".join(sorted(settings.allowed_extensions_set))
        raise HTTPException(status_code=400, detail=f"unsupported file type. Allowed: {allowed}")

    job_id = str(uuid.uuid4())
    job = Job(
        id=job_id,
        filename=filename,
        language=language if language in {"ru", "en"} else None,
    )
    destination = settings.data_dir / "uploads" / job_id / filename
    _save_upload(file, destination)

    db.add(job)
    db.commit()
    db.refresh(job)

    if settings.tasks_eager:
        pipeline.run_inline(job.id)
        db.expire_all()
        db.refresh(job)
    else:
        process_job.delay(job.id)

    return job


@router.get("/jobs/{job_id}", response_model=JobRead)
def get_job(job_id: str, db: Session = Depends(get_db)) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return job


@router.get("/jobs/{job_id}/transcript", response_model=TranscriptRead)
def get_transcript(job_id: str, db: Session = Depends(get_db)) -> TranscriptRead:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    segments = db.scalars(
        select(Segment).where(Segment.job_id == job_id).order_by(Segment.start)
    ).all()
    return TranscriptRead(
        job=JobRead.model_validate(job),
        segments=[SegmentRead.model_validate(segment) for segment in segments],
    )


@router.get("/jobs/{job_id}/export")
def export_job(
    job_id: str,
    fmt: str = Query("srt", alias="format", pattern="^(srt|vtt|txt|json)$"),
    db: Session = Depends(get_db),
) -> Response:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    if job.status != JobStatus.completed.value:
        raise HTTPException(status_code=409, detail="job is not completed")

    segments = db.scalars(
        select(Segment).where(Segment.job_id == job_id).order_by(Segment.start)
    ).all()
    body = export_transcript(segments, fmt)
    filename = f"parascribe-{job_id}.{fmt}"
    return Response(
        content=body,
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
