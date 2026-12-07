from __future__ import annotations

from dataclasses import dataclass

from .chunker import Chunk
from .types import Segment, Word


@dataclass
class ChunkResult:
    chunk: Chunk
    segments: list[Segment]


def _normalize_text(text: str) -> str:
    return " ".join(text.split())


def _normalize_word(text: str) -> str:
    return "".join(character for character in text.lower() if character.isalnum())


def _dedupe_words(words: list[Word]) -> list[Word]:
    """Drop duplicate words that overlap in time.

    Overlapping chunks often recognize the same word with slightly different
    timestamps. Legitimate repeated words are sequential, so they do not
    overlap. A small lookback keeps this effectively linear.
    """

    ordered = sorted(words, key=lambda word: (word.start, word.end))
    kept: list[Word] = []

    for word in ordered:
        normalized = _normalize_word(word.text)
        if not normalized:
            kept.append(word)
            continue

        duplicate = False
        for previous in reversed(kept[-8:]):
            if _normalize_word(previous.text) != normalized:
                continue

            overlap = min(previous.end, word.end) - max(previous.start, word.start)
            shorter = max(
                0.001,
                min(previous.end - previous.start, word.end - word.start),
            )
            if overlap > 0 and overlap / shorter >= 0.3:
                duplicate = True
                break

        if not duplicate:
            kept.append(word)

    return kept


def _segment_from_words(words: list[Word]) -> Segment:
    text = _normalize_text("".join(word.text for word in words))
    return Segment(
        start=words[0].start,
        end=words[-1].end,
        text=text,
        words=list(words),
        speaker=words[0].speaker,
    )


def _words_to_segments(words: list[Word]) -> list[Segment]:
    segments: list[Segment] = []
    current: list[Word] = []

    for word in words:
        if not current:
            current = [word]
            continue

        gap = word.start - current[-1].end
        duration = word.end - current[0].start
        if gap > 0.8 or duration > 12.0:
            segments.append(_segment_from_words(current))
            current = [word]
        else:
            current.append(word)

    if current:
        segments.append(_segment_from_words(current))
    return segments


def _keep_segment_midpoint(
    start: float, end: float, cut_before: float | None, cut_after: float | None
) -> bool:
    midpoint = (start + end) / 2
    if cut_before is not None and midpoint < cut_before:
        return False
    return not (cut_after is not None and midpoint >= cut_after)


def _merge_adjacent(segments: list[Segment]) -> list[Segment]:
    merged: list[Segment] = []
    for segment in sorted(segments, key=lambda item: (item.start, item.end)):
        text = _normalize_text(segment.text)
        if not text:
            continue
        if (
            merged
            and segment.start - merged[-1].end < 0.8
            and segment.end - merged[-1].start < 12.0
            and segment.speaker == merged[-1].speaker
        ):
            merged[-1].end = max(merged[-1].end, segment.end)
            merged[-1].text = _normalize_text(f"{merged[-1].text} {text}")
        elif merged and text.lower() == merged[-1].text.lower():
            merged[-1].end = max(merged[-1].end, segment.end)
        else:
            merged.append(
                Segment(
                    start=segment.start,
                    end=segment.end,
                    text=text,
                    words=list(segment.words),
                    speaker=segment.speaker,
                )
            )
    return merged


def _merge_fallback_segments(
    ordered: list[ChunkResult],
) -> list[Segment]:
    cut_before: dict[int, float] = {}
    cut_after: dict[int, float] = {}

    for previous, following in zip(ordered, ordered[1:], strict=False):
        cut = (following.chunk.extract_start + previous.chunk.extract_end) / 2
        cut_after[previous.chunk.index] = cut
        cut_before[following.chunk.index] = cut

    segments: list[Segment] = []
    for result in ordered:
        offset = result.chunk.extract_start
        before = cut_before.get(result.chunk.index)
        after = cut_after.get(result.chunk.index)
        for segment in result.segments:
            start = segment.start + offset
            end = segment.end + offset
            if not _keep_segment_midpoint(start, end, before, after):
                continue
            text = _normalize_text(segment.text)
            if not text:
                continue
            segments.append(
                Segment(
                    start=start,
                    end=end,
                    text=text,
                    speaker=segment.speaker,
                )
            )
    return _merge_adjacent(segments)


def merge_chunk_results(results: list[ChunkResult]) -> list[Segment]:
    if not results:
        return []

    ordered = sorted(results, key=lambda item: item.chunk.index)
    all_words: list[Word] = []
    has_words = False

    for result in ordered:
        offset = result.chunk.extract_start
        for segment in result.segments:
            if not segment.words:
                continue
            has_words = True
            all_words.extend(
                Word(
                    start=word.start + offset,
                    end=word.end + offset,
                    text=word.text,
                    speaker=segment.speaker,
                )
                for word in segment.words
            )

    if not has_words:
        return _merge_fallback_segments(ordered)

    words = _dedupe_words(all_words)
    return _words_to_segments(words)
