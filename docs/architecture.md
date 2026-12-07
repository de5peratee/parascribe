# Architecture

Parascribe is a small, local-first pipeline with clear boundaries. The goal is to keep the first version runnable on a laptop and make the scaling path obvious.

## Components

| Component | Responsibility |
| --- | --- |
| API | Upload, job status, transcript, export, built frontend |
| Storage | Raw uploads, extracted audio, chunk audio, chunk results |
| Audio | ffmpeg extraction, duration, silence detection, chunk slicing |
| Chunker | Speech-aware chunk boundaries with overlap |
| Queue | Redis-backed Celery tasks |
| Workers | Parallel transcription, one chunk per task |
| Merger | Global timestamps, overlap deduplication, segment merging |
| Database | Jobs and transcript segments |
| Web UI | React upload, progress, transcript search, export |

## Frontend

The UI is a React 19 + TypeScript application built with Vite. Styling uses Tailwind CSS 4 and shadcn/ui components adapted to the project palette. The interface is deliberately sparse: Literata for display text, Golos Text for the interface, one accent color, and no decorative graphics. There is no runtime UI framework on the server.

Development runs Vite on port 5173 and proxies `/api` to uvicorn on port 8000. Production builds `frontend/dist` in a Node stage and copies it into the API image. FastAPI mounts that directory at `/`, so one container serves both the UI and the API.

The job link is resumable: `/?job=<id>` reads the job status and transcript again after a reload. The link is local and unauthenticated, like the rest of Phase 1.

## Data flow

```text
upload -> data/uploads/<job>/<file>
       -> ffmpeg -> data/audio/<job>.wav
       -> silencedetect -> speech intervals
       -> chunker -> data/chunks/<job>/<index>.wav
       -> Redis -> transcribe_chunk tasks
       -> data/results/<job>/<index>.json
       -> merge -> PostgreSQL segments
       -> GET /api/jobs/<id>/transcript
       -> React UI -> SRT, VTT, TXT, JSON
```

## Job state machine

```text
pending -> processing -> completed
                     \-> failed
```

`progress` moves from 0 to 100. A failed job keeps the error message and does not expose a partial transcript as complete.

## Storage

Phase 1 uses the local filesystem under `PARASCRIBE_DATA_DIR`:

```text
data/
  uploads/<job_id>/<filename>
  audio/<job_id>.wav
  chunks/<job_id>/<index>.wav
  results/<job_id>/<index>.json
```

The API and worker share the same volume in Docker. An S3/MinIO adapter is planned. The interface is intentionally small so storage can be swapped without touching the pipeline.

## Parallelism

Each chunk is an independent Celery task. The worker count controls parallelism.

| Hardware | Suggested setup |
| --- | --- |
| 2 vCPU, 4 GB RAM | 1 worker, `small` int8, 2 threads |
| 4 vCPU, 8 GB RAM | 2 workers, `small` int8, 2 threads each |
| 8 vCPU, 16 GB RAM | 4 workers, `base` or `small` int8 |
| GPU 4 GB VRAM | 1 worker, `small` or `medium`, float16 |
| GPU 8 GB+ VRAM | 1 worker, `large-v3`, float16 or int8_float16 |

Each worker loads its own model. Memory grows with worker count, not with audio length. More workers on 2 vCPU will compete for the same cores, so the default is one worker.

## CPU and GPU

Default:

```env
PARASCRIBE_WHISPER_DEVICE=auto
PARASCRIBE_WHISPER_COMPUTE_TYPE=int8
```

`auto` uses CUDA when CTranslate2 sees a GPU, otherwise CPU. For a GPU worker, set:

```env
PARASCRIBE_WHISPER_DEVICE=cuda
PARASCRIBE_WHISPER_COMPUTE_TYPE=float16
```

Docker Compose GPU support requires the NVIDIA container toolkit. The repository ships a worker override:

```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

It switches the worker to `cuda` and `float16`, and reserves one GPU. Keep the API and database on CPU. Only the worker needs the GPU.

## Dependency note

The `whisper` extra pins `av<19`. `faster-whisper` 1.2.1 still passes `metadata_errors` to `av.open`, and PyAV 19 removed that argument. The pin can be removed when faster-whisper ships the PyAV 19 change.

## Reference hardware

- Local laptop: i7-12650H, 16 threads, 15.6 GB RAM, RTX 3050 4 GB.
- Small VPS: 2 vCPU, 5.8 GB RAM, no GPU.

The VPS can run a demo with one worker and short files. It is not a public multi-user service. The laptop can use the GPU for faster transcription, but the default CPU path must remain correct.

## Failure handling

- Upload validation: extension, size, safe filename.
- Audio errors: raise a domain error and fail the job with a readable message.
- Chunk failure: the task marks the job failed. A retry policy can be added per chunk.
- Merge errors: the job fails; raw chunk results remain for debugging.
- Cleanup: a scheduled cleanup for old jobs and files is planned.

## Security

- No authentication in Phase 1. Run locally or behind a private network.
- Uploads are stored under a generated job ID, not the original filename.
- ffmpeg runs as a subprocess with a timeout.
- No shell interpolation of user input.
- External providers are opt-in and bring-your-own-key. Audio leaves the machine only when the user configures a provider.

## External provider limits

These are reference points, not guarantees. Check the provider's current terms before building a public service.

- Groq free tier: Whisper large-v3/turbo, 20 RPM, 2,000 requests/day, 7,200 audio seconds/hour, 28,800 audio seconds/day, 25 MB uploads. Shared keys should not power a public app.
- OpenAI Whisper: paid per minute, 25 MB per request. Chunking is required for longer files.
- Gemini free tier: model-specific limits and terms; not a stable STT contract.
- Hugging Face Inference: useful for experiments, not a production SLA.

Local faster-whisper has no per-minute cost and no external rate limit. It is the default for a reason.

## Why not a single service?

A monolith would be simpler, but the project is also a demonstration of queueing, worker isolation, retries, and storage boundaries. The split is limited to API, worker, database, and Redis. No microservice sprawl.
