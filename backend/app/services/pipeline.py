from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..config import settings
from ..db import SessionLocal
from ..models import Job, JobStatus
from ..models import Segment as SegmentModel
from .audio import detect_speech_intervals, extract_audio, extract_chunk, probe_duration
from .chunker import Chunk, build_chunks
from .merger import ChunkResult, merge_chunk_results
from .transcriber import get_transcriber
from .types import Segment, Word


class PipelineError(RuntimeError):
    pass


def _upload_path(job: Job) -> Path:
    return settings.data_dir / "uploads" / job.id / job.filename


def _audio_path(job_id: str) -> Path:
    return settings.data_dir / "audio" / f"{job_id}.wav"


def _chunks_dir(job_id: str) -> Path:
    return settings.data_dir / "chunks" / job_id


def _results_dir(job_id: str) -> Path:
    return settings.data_dir / "results" / job_id


def _chunk_from_dict(data: dict) -> Chunk:
    return Chunk(**data)


def _segment_from_dict(data: dict) -> Segment:
    words = [Word(**word) for word in data.get("words", [])]
    return Segment(
        start=float(data["start"]),
        end=float(data["end"]),
        text=str(data["text"]),
        words=words,
        speaker=data.get("speaker"),
    )


def _chunks_for_job(job: Job) -> list[Chunk]:
    return [_chunk_from_dict(item) for item in (job.chunks_json or [])]


def prepare_job(session: Session, job_id: str) -> list[Chunk]:
    job = session.get(Job, job_id)
    if job is None:
        raise PipelineError(f"job not found: {job_id}")

    job.status = JobStatus.processing.value
    job.progress = 1
    job.error = None
    session.commit()

    source = _upload_path(job)
    if not source.exists():
        raise PipelineError(f"upload not found: {source}")

    audio = _audio_path(job.id)
    extract_audio(source, audio)
    duration = probe_duration(audio)
    speech = detect_speech_intervals(
        audio,
        noise_db=settings.silence_noise_db,
        min_silence=settings.silence_min_dur,
    )
    chunks = build_chunks(
        speech,
        duration,
        target_sec=settings.chunk_target_sec,
        max_sec=settings.chunk_max_sec,
        min_sec=settings.chunk_min_sec,
        overlap_sec=settings.chunk_overlap_sec,
    )

    job.duration_sec = duration
    job.chunks_json = [asdict(chunk) for chunk in chunks]
    job.progress = 5
    if not chunks:
        job.status = JobStatus.completed.value
        job.progress = 100
        session.commit()
        return []

    session.commit()

    chunks_dir = _chunks_dir(job.id)
    for chunk in chunks:
        extract_chunk(
            audio,
            chunks_dir / f"{chunk.index}.wav",
            chunk.extract_start,
            chunk.extract_end,
        )
    return chunks


def transcribe_chunk(session: Session, job_id: str, index: int) -> str:
    job = session.get(Job, job_id)
    if job is None:
        raise PipelineError(f"job not found: {job_id}")
    if job.chunks_json is None:
        raise PipelineError(f"job has no chunks: {job_id}")

    chunks = _chunks_for_job(job)
    chunk = next((item for item in chunks if item.index == index), None)
    if chunk is None:
        raise PipelineError(f"chunk {index} not found for job {job_id}")

    results_dir = _results_dir(job_id)
    result_path = results_dir / f"{index}.json"
    if result_path.exists():
        return str(result_path)

    chunk_path = _chunks_dir(job_id) / f"{index}.wav"
    transcriber = get_transcriber()
    result = transcriber.transcribe(chunk_path, language=job.language)

    if job.language is None and result.language:
        job.language = result.language

    payload = {
        "language": result.language,
        "segments": [asdict(segment) for segment in result.segments],
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    progress = 5 + int(((index + 1) / len(chunks)) * 90)
    job.progress = max(job.progress, min(progress, 95))
    session.commit()
    return str(result_path)


def merge_job(session: Session, job_id: str) -> None:
    job = session.get(Job, job_id)
    if job is None:
        raise PipelineError(f"job not found: {job_id}")
    if not job.chunks_json:
        job.status = JobStatus.completed.value
        job.progress = 100
        session.commit()
        return

    chunks = _chunks_for_job(job)
    results: list[ChunkResult] = []
    for chunk in chunks:
        result_path = _results_dir(job_id) / f"{chunk.index}.json"
        if not result_path.exists():
            raise PipelineError(f"missing chunk result: {result_path}")
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        segments = [_segment_from_dict(item) for item in payload.get("segments", [])]
        results.append(ChunkResult(chunk=chunk, segments=segments))

    merged = merge_chunk_results(results)

    session.execute(delete(SegmentModel).where(SegmentModel.job_id == job_id))
    for segment in merged:
        session.add(
            SegmentModel(
                job_id=job_id,
                start=segment.start,
                end=segment.end,
                text=segment.text,
                speaker=segment.speaker,
            )
        )

    job.status = JobStatus.completed.value
    job.progress = 100
    session.commit()


def fail_job(session: Session, job_id: str, error: Exception | str) -> None:
    job = session.get(Job, job_id)
    if job is None:
        return
    job.status = JobStatus.failed.value
    job.error = str(error)[:2000]
    session.commit()


def run_inline(job_id: str) -> None:
    with SessionLocal() as session:
        try:
            chunks = prepare_job(session, job_id)
            if not chunks:
                return
            for chunk in chunks:
                transcribe_chunk(session, job_id, chunk.index)
            merge_job(session, job_id)
        except Exception as exc:
            session.rollback()
            fail_job(session, job_id, exc)
            raise
