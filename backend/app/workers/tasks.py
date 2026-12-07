from celery import chord

from ..db import SessionLocal
from ..services import pipeline
from .celery_app import celery_app


@celery_app.task(name="parascribe.process_job")
def process_job(job_id: str) -> None:
    with SessionLocal() as session:
        try:
            chunks = pipeline.prepare_job(session, job_id)
        except Exception as exc:
            session.rollback()
            pipeline.fail_job(session, job_id, exc)
            raise

    if not chunks:
        return

    header = [transcribe_chunk.s(job_id, chunk.index) for chunk in chunks]
    chord(header)(merge_job.s(job_id))


@celery_app.task(name="parascribe.transcribe_chunk")
def transcribe_chunk(job_id: str, index: int) -> str:
    with SessionLocal() as session:
        try:
            return pipeline.transcribe_chunk(session, job_id, index)
        except Exception as exc:
            session.rollback()
            pipeline.fail_job(session, job_id, exc)
            raise


@celery_app.task(name="parascribe.merge_job")
def merge_job(results: list[str] | None, job_id: str) -> None:
    with SessionLocal() as session:
        try:
            pipeline.merge_job(session, job_id)
        except Exception as exc:
            session.rollback()
            pipeline.fail_job(session, job_id, exc)
            raise
