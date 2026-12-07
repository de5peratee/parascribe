"""Insert a completed demo job for UI work.

Usage:
    python scripts/seed_demo.py

The script writes to the database configured by PARASCRIBE_DATABASE_URL
(SQLite by default). It is safe to run more than once.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.db import SessionLocal, init_db  # noqa: E402
from app.models import Job, JobStatus, Segment, utcnow  # noqa: E402

DEMO_ID = "11111111-2222-4333-8444-555555555555"
DEMO_FILENAME = "pipeline-notes.wav"

SEGMENTS = [
    (0.0, 6.4, "Most transcription tools send the whole recording as one request. That works until the file gets long."),
    (6.4, 14.2, "Parascribe starts by finding the silences, then cuts the audio into speech-aware chunks with a small overlap."),
    (14.2, 22.8, "Each chunk becomes an independent task. Workers pick them up in parallel, so the queue moves even on a CPU."),
    (22.8, 31.5, "The merge step converts local timestamps to global time and removes duplicate words at the chunk boundaries."),
    (31.5, 39.0, "What you get is one timeline, not a pile of partial transcripts."),
    (39.0, 47.6, "Exports are plain SRT, VTT, TXT, or JSON. No lock-in, no third-party service in the default path."),
    (47.6, 56.2, "The model is faster-whisper small with int8 on CPU. A GPU is optional, not required."),
    (56.2, 64.0, "Next comes speaker diarization, then chapters and transcript Q&A with timestamped citations."),
]


def main() -> None:
    init_db()
    with SessionLocal() as db:
        existing = db.get(Job, DEMO_ID)
        if existing is not None:
            db.delete(existing)
            db.flush()

        job = Job(
            id=DEMO_ID,
            filename=DEMO_FILENAME,
            status=JobStatus.completed.value,
            progress=100,
            language="en",
            duration_sec=SEGMENTS[-1][1],
            created_at=utcnow(),
        )
        db.add(job)
        db.flush()
        db.add_all(
            [
                Segment(job_id=DEMO_ID, start=start, end=end, text=text)
                for start, end, text in SEGMENTS
            ]
        )
        db.commit()

    print(f"Seeded {len(SEGMENTS)} segments for job {DEMO_ID}.")


if __name__ == "__main__":
    main()
