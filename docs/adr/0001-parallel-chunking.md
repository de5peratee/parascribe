# ADR 0001: Parallel chunk transcription

## Status

Accepted.

## Context

A 2-hour recording sent to Whisper in one request is slow, can exceed provider file limits, and gives no progress feedback. Sequential transcription of a long file also leaves most CPU or GPU cores idle.

## Decision

Split the audio into speech-aware chunks and transcribe chunks in parallel with Celery workers. Each chunk is an independent task. A chord callback merges the results.

## Consequences

Positive:

- Faster wall-clock time on multi-core machines.
- Progress can be reported per chunk.
- Provider file limits are easy to respect.
- A single bad chunk can be retried without redoing the whole file.

Negative:

- The merge step must handle overlapping text and timestamps.
- More moving parts: Redis, workers, chunk files.
- On 2 vCPU, extra workers compete for the same cores, so the default is one worker.

## Alternatives considered

- **One request per file:** simpler, but slow and limited by provider size caps.
- **Fixed-size chunks:** simple, but cuts words and produces poor boundaries.
- **Streaming transcription:** lower latency for live audio, but a different product and much more complex.
- **One worker with a long file:** no merge complexity, but no parallelism and no progress granularity.

## Notes

The chunk count is stored in the job. The worker count is a deployment decision, not a code decision.
