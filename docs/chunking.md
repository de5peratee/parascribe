# Chunking and merging

The chunker is the part that makes parallel transcription safe. Fixed cuts are simple but slice words and produce bad timestamps. Parascribe cuts near silence and uses a small overlap to cover uncertain boundaries.

## 1. Speech detection

Phase 1 uses ffmpeg `silencedetect`:

```bash
ffmpeg -i audio.wav -af silencedetect=noise=-35dB:d=0.35 -f null -
```

The parser turns silence intervals into speech intervals:

```text
silence: [12.0, 13.1], [40.2, 41.0]
speech:  [0, 12.0], [13.1, 40.2], [41.0, duration]
```

If no silence is detected, the whole file is one speech interval. If the file is silent, the chunker falls back to fixed windows.

Silero VAD is a later upgrade behind the same interface.

## 2. Building cores

A **core** is the speech region a chunk is responsible for. The chunker walks speech intervals and closes a core when:

- adding the next interval would exceed `CHUNK_MAX_SEC`, or
- the current core has reached `CHUNK_TARGET_SEC` and the gap to the next interval is at least 0.4 seconds.

Short cores are extended to `CHUNK_MIN_SEC` when possible. A single continuous speech interval longer than `CHUNK_MAX_SEC` is split into fixed windows.

## 3. Adding overlap

Each core is expanded by half of `CHUNK_OVERLAP_SEC` on both sides, clamped to the audio duration:

```text
extract_start = max(0, core_start - overlap / 2)
extract_end   = min(duration, core_end + overlap / 2)
```

The worker transcribes `[extract_start, extract_end]`. The overlap means a word near the cut is present in both neighboring chunks.

## 4. Merging

Each chunk returns segments with local timestamps. The merger converts them to global time:

```text
global_start = chunk.extract_start + local_start
global_end   = chunk.extract_start + local_end
```

With word timestamps, the merger collects all words from all chunks, sorts them by start time, and removes duplicates. Two words with the same normalized text that overlap in time by at least 30 percent are treated as the same word seen by two chunks. Legitimate repeated words are sequential and do not overlap, so they are kept. This is more robust than assigning words by a single cut, because the two chunks can disagree slightly on the word timestamps. A small lookback keeps the deduplication effectively linear.

For chunks without word timestamps, the merger falls back to segment midpoints and the overlap cut:

```text
overlap_start = next.extract_start
overlap_end   = prev.extract_end
cut           = (overlap_start + overlap_end) / 2
```

A fallback segment belongs to the previous chunk if its midpoint is before the cut, otherwise to the next chunk.

## 5. Rebuilding segments

After deduplication, words are grouped into segments when:

- the gap is under 0.8 seconds,
- the combined duration is under 12 seconds,
- the speaker is the same (speaker support is planned).

Text is whitespace-normalized. A final pass removes consecutive identical segments that can appear when two chunks produce the same sentence with slightly different timestamps.

## 6. Edge cases

| Case | Behavior |
| --- | --- |
| No speech detected | Fixed windows, transcript may be empty |
| One long speech interval | Split into max-length windows with overlap |
| Very short file | One chunk |
| Chunk with no words | Segment midpoint fallback |
| Word crossing a cut | Collapsed by time-overlap word dedupe |
| Duplicate sentence at boundary | Word dedupe plus duplicate pass |
| Missing timestamps | Segment-level fallback |

## 7. Test plan

- Chunks cover every speech interval.
- No chunk exceeds `CHUNK_MAX_SEC` in its core.
- Adjacent chunks overlap by the configured amount.
- A word in the overlap appears once.
- A word crossing the cut appears once.
- A legitimate repeated word is kept when the two occurrences do not overlap.
- SRT/VTT timestamps are monotonic.
- A silent file produces a failed or empty transcript without hanging.
