# Parascribe

[![CI](https://github.com/de5peratee/parascribe/actions/workflows/ci.yml/badge.svg)](https://github.com/de5peratee/parascribe/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-0f2a22?style=flat-square&labelColor=050a08)
![License](https://img.shields.io/badge/license-MIT-c08a52?style=flat-square&labelColor=050a08)
![Status](https://img.shields.io/badge/status-phase%201-1e5c4f?style=flat-square&labelColor=050a08)

Self-hosted audio intelligence. Upload audio or video, get a timestamped transcript with parallel chunk processing, and grow it into speakers, chapters, and transcript Q&A.

![Parascribe upload screen](docs/assets/ui.png)

Most transcription tools are thin API wrappers. Parascribe is built around a parallel chunk pipeline:

- VAD splits audio at silence boundaries.
- Chunks are transcribed concurrently by workers.
- Results are merged with word-level timestamps and overlap deduplication.
- The transcript is exported as SRT, VTT, TXT, or JSON.

It runs locally with free models, supports CPU and GPU, and is designed to scale from a laptop to a small worker pool.

## Status

Phase 1 is in progress: upload, audio extraction, VAD chunking, parallel transcription, merge, transcript API, and export.

Roadmap:

- [x] Repository, architecture, chunking and merge design
- [ ] Phase 1: upload, VAD chunking, parallel transcription, merge, export
- [ ] Phase 2: transcript editor with waveform and click-to-play
- [ ] Phase 3: speaker diarization and word alignment
- [ ] Phase 4: LLM post-processing: chapters, summary, action items
- [ ] Phase 5: transcript Q&A with timestamped citations
- [ ] Phase 6: eval dashboard, model routing, multi-user

## Architecture

```mermaid
flowchart LR
    U[Upload] --> S[Storage]
    S --> F[ffmpeg]
    F --> V[VAD chunker]
    V --> Q[Redis queue]
    Q --> W1[Worker 1]
    Q --> W2[Worker 2]
    W1 --> M[Merge]
    W2 --> M
    M --> DB[(PostgreSQL)]
    DB --> UI[Web UI]
```

See [docs/architecture.md](docs/architecture.md) for components and scaling.

## Quickstart with Docker

```bash
cp .env.example .env
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000).

The default worker uses CPU-friendly `faster-whisper` with `small` and `int8`.

For an NVIDIA GPU with the container toolkit:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

This switches the worker to `cuda`, `float16`, and requests one GPU. See [docs/architecture.md](docs/architecture.md#gpu-worker).

## Local development

Requirements: Python 3.12 and ffmpeg.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev,whisper]"
uvicorn app.main:app --reload --app-dir backend
```

For a quick local run without Redis or Celery, set:

```env
PARASCRIBE_TASKS_EAGER=true
PARASCRIBE_TRANSCRIBER=fake
```

`fake` returns a placeholder transcript and is useful for UI work. The eager mode blocks the upload request until the job finishes.

## Configuration

All settings use the `PARASCRIBE_` prefix. See [.env.example](.env.example).

Important values:

- `PARASCRIBE_WHISPER_MODEL`: `tiny`, `base`, `small`, `medium`, `large-v3`
- `PARASCRIBE_WHISPER_DEVICE`: `auto`, `cpu`, `cuda`
- `PARASCRIBE_WHISPER_COMPUTE_TYPE`: `int8`, `float16`, `int8_float16`
- `PARASCRIBE_CHUNK_TARGET_SEC`: target speech length per chunk
- `PARASCRIBE_CHUNK_OVERLAP_SEC`: overlap used to avoid cut words
- `PARASCRIBE_MAX_UPLOAD_MB`: upload limit

## Benchmarks

The benchmark harness will compare sequential and parallel transcription on the same audio:

| Metric | What it shows |
| --- | --- |
| RTF | processing time divided by audio duration |
| Speedup | sequential time divided by parallel time |
| WER | transcript quality on a verified sample |
| Boundary errors | duplicate or missing words at chunk cuts |
| Queue wait | time from upload to first worker |
| Cost | local compute or provider cost per audio hour |

Results will be added in `docs/benchmarks.md` after Phase 1.

## Design decisions

- **Silence-aware chunks.** Fixed cuts slice words in half. The chunker uses speech intervals and cuts near silence.
- **Overlap plus word-level dedupe.** Adjacent chunks overlap, duplicate words with the same text and overlapping time are collapsed, and segments without word timestamps fall back to midpoint assignment.
- **CPU first, GPU optional.** The default works on a laptop. A GPU worker is an optional override.
- **Free models first.** `faster-whisper` runs locally. Cloud providers are optional and bring-your-own-key.
- **Honest limits.** One worker on 2 vCPU is a demo, not a public service. Scaling needs more workers or a GPU.

## Limitations

- No speaker diarization yet.
- No authentication or multi-user quotas yet.
- Local filesystem storage in Phase 1; S3/MinIO comes later.
- Cloud provider adapters and model routing are planned, not implemented.

## License

MIT. See [LICENSE](LICENSE).
