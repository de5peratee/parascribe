# Benchmarks

Benchmarks are part of the product, not a README decoration. The same audio and the same model must be used across runs.

## Metrics

| Metric | Definition | Why it matters |
| --- | --- | --- |
| RTF | processing seconds / audio seconds | Lower is better; 0.5 means 10 minutes of audio in 5 minutes |
| Speedup | sequential time / parallel time | Shows whether extra workers actually help |
| WER | word error rate against a verified transcript | Catches quality loss from chunking |
| Boundary errors | duplicate or missing words at chunk cuts | The main risk of parallel chunking |
| Queue wait | upload to first worker start | User-facing latency |
| Cost | local compute or provider cost per audio hour | Makes free versus paid explicit |

## Method

1. Use a public speech sample with a known transcript, or a manually verified clip.
2. Run the same model and language setting.
3. Warm the model once, then measure three runs and take the median.
4. Run sequential as a baseline.
5. Run with 1, 2, and 4 workers where the hardware allows.
6. Record CPU model, RAM, GPU, model size, compute type, and beam size.
7. Normalize text before WER: lowercase, strip punctuation, collapse whitespace.

## Results

One CPU smoke run is recorded below. It checks the chunking and merge path on a multi-chunk file. It is not a WER sample and it is not a 10-minute comparison.

### Smoke run

Measured on 2026-12-07.

| Hardware | Model | Compute | Workers | Audio | Wall time | RTF | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| i7-12650H, Docker Desktop/WSL2, 16 threads | small | int8 | 1 | 2:12 | 70.9 s | 0.54 | 12 repeated loops of a public-domain speech sample; 15 segments; the model was warm; checks chunking and merge, not WER |

The repeated source makes this useful for pipeline correctness and rough RTF only. A natural 10-minute recording and a WER reference are still needed before comparing workers or providers.

### CPU reference

| Hardware | Model | Compute | Workers | Audio | RTF | Speedup | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pending | small | int8 | 1 | 10 min | pending | 1.00x | baseline |
| pending | small | int8 | 2 | 10 min | pending | pending | CPU contention expected |

### GPU reference

| Hardware | Model | Compute | Workers | Audio | RTF | Speedup | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RTX 3050 4 GB | small | float16 | 1 | 10 min | pending | pending | local laptop |

### Provider comparison

| Provider | Model | Cost | Limit | Notes |
| --- | --- | --- | --- | --- |
| local | faster-whisper small | compute only | none | default |
| Groq free | whisper-large-v3-turbo | free tier | 20 RPM, 2,000 RPD, 8 audio hours/day | shared key is not a public service |
| OpenAI | whisper-1 | paid per minute | 25 MB per request | optional fallback |

## How to run

A benchmark command is planned. Until it lands, run a fixed sample through the API with one worker, record wall time and audio duration, then repeat with more workers. Keep the model, compute type, beam size, and language fixed.

## Reporting rules

- Report actual values, including bad ones.
- State the sample size and the language.
- Do not compare runs with different models or beam sizes.
- Treat small-sample WER differences as noise unless the confidence interval supports the claim.
