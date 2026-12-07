# ADR 0002: Overlap and word-level dedupe

## Status

Accepted.

## Context

Speech-aware chunks can still cut a word when silence detection is imperfect. Without overlap, a word at the boundary can disappear. With overlap, the same word can appear twice with slightly different timestamps.

## Decision

Add a small overlap to both sides of each chunk. With word timestamps, collect all words from all chunks, convert them to global time, sort them by start, and remove duplicates:

- normalize word text for comparison,
- treat two words as the same if they have the same normalized text and overlap in time by at least 30 percent of the shorter duration,
- keep the first occurrence and drop the later duplicate.

Legitimate repeated words are sequential and do not overlap, so they are kept. A small lookback limits comparisons to recent words and keeps the pass effectively linear.

If word timestamps are missing, fall back to segment midpoints and the overlap cut:

```text
cut = (next.extract_start + prev.extract_end) / 2
segment midpoint < cut -> previous chunk
segment midpoint >= cut -> next chunk
```

## Consequences

Positive:

- No missing words at chunk boundaries.
- No duplicate words in the common case.
- Tolerant of small timestamp disagreements between chunks.
- Deterministic and testable.

Negative:

- A rare case of two different words with the same text overlapping in time could be collapsed incorrectly.
- The first version does not repair a word that both chunks misrecognize differently.
- Segment-level fallback still exists for models without word timestamps.

## Alternatives considered

- **No overlap:** risk of lost words.
- **Single midpoint cut for words:** fragile when the two chunks disagree on timestamps.
- **Fuzzy suffix/prefix text matching only:** can merge unrelated repeated phrases.
- **Fixed overlap with no dedupe:** guaranteed duplicates.

## Notes

The initial implementation used a midpoint cut for words. The word-level time-overlap dedupe replaced it after tests showed that the same word can be assigned to both sides when the two chunks disagree on timestamps. The midpoint rule remains the fallback for segments without words.
