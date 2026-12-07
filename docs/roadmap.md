# Roadmap

The project is built in phases. Each phase has a deliverable, tests, and a benchmark where it makes sense. Commit history is real: no backdating and no fake "one commit per day" theater.

## Phase 1: working transcription pipeline

Deliverables:

- FastAPI upload, job status, transcript, export.
- ffmpeg audio extraction and duration probe.
- Silence detection and speech-aware chunking with overlap.
- Redis + Celery parallel chunk transcription.
- Merge with global timestamps and overlap deduplication.
- SRT, VTT, TXT, JSON export.
- React, Tailwind, and shadcn/ui web UI with upload, progress, transcript search, and export.
- Docker Compose with API, worker, Redis, PostgreSQL.
- Tests for chunker, merger, exporter, API.
- README, architecture, chunking doc, ADRs.

Acceptance:

- `docker compose up` works from a clean clone.
- A 10-minute file with a local `small` model produces a transcript.
- The chunk plan and overlap are stored in the job metadata.
- Exports are valid SRT/VTT/TXT/JSON.
- `ruff`, `pytest`, the frontend lint, and the frontend build pass in CI.

## Phase 2: transcript editor

Deliverables:

- Waveform with click-to-play.
- Segment editing and timestamp correction.
- Keyboard navigation and segment selection.
- Save edits back to the database.
- Export after edits.

Acceptance:

- Clicking a segment seeks the audio.
- Edits survive a page reload.
- Long transcripts remain responsive.

## Phase 3: speakers and alignment

Deliverables:

- Speaker diarization with pyannote.
- Speaker labels and colors.
- Word-level alignment and confidence.
- DER evaluation on a small labeled set.

Acceptance:

- Two-speaker sample is split correctly.
- Speaker labels survive export.
- Diarization runs as an optional worker because it is memory-heavy.

## Phase 4: LLM post-processing

Deliverables:

- Chapters and section titles.
- Summary and action items.
- Keyword extraction.
- Provider abstraction: local model, Groq, OpenAI, or any OpenAI-compatible endpoint.
- Prompt versioning and structured outputs.

Acceptance:

- Every generated item cites the transcript range it came from.
- A failed LLM call does not break the transcript.
- Cost and latency are recorded per job.

## Phase 5: transcript Q&A

Deliverables:

- Ask questions over a transcript.
- Answers with timestamped citations.
- Abstention when the answer is not present.
- Eval set for answer correctness and citation accuracy.

Acceptance:

- Answers link to the exact transcript range.
- Unanswerable questions return a clear refusal.
- Eval results are reproducible.

## Phase 6: platform

Deliverables:

- User accounts, quotas, API keys.
- S3/MinIO storage adapter.
- Model routing by language, length, cost, and latency.
- Eval dashboard: RTF, WER, DER, queue wait, cost.
- Deployment behind Traefik with a small CPU worker and optional GPU worker.

Acceptance:

- Two users can run jobs without seeing each other's data.
- A failed provider falls back according to policy.
- The dashboard shows the cost and latency of the last 100 jobs.

## Non-goals for now

- Fine-tuning a speech model.
- A multi-tenant billing system.
- A mobile app.
- Real-time streaming transcription.
- A Kubernetes deployment.

These are valid later, but they would slow down the first useful version.
