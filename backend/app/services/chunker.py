from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    index: int
    core_start: float
    core_end: float
    extract_start: float
    extract_end: float


def _normalize_intervals(
    intervals: list[tuple[float, float]], duration: float
) -> list[tuple[float, float]]:
    cleaned: list[tuple[float, float]] = []
    for start, end in intervals:
        start = max(0.0, min(float(start), duration))
        end = max(0.0, min(float(end), duration))
        if end - start >= 0.05:
            cleaned.append((start, end))

    cleaned.sort()
    merged: list[list[float]] = []
    for start, end in cleaned:
        if not merged:
            merged.append([start, end])
            continue
        previous = merged[-1]
        if start - previous[1] <= 0.25:
            previous[1] = max(previous[1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def _fixed_cores(duration: float, max_sec: float) -> list[tuple[float, float]]:
    cores: list[tuple[float, float]] = []
    start = 0.0
    while start < duration - 0.05:
        end = min(duration, start + max_sec)
        cores.append((start, end))
        if end >= duration:
            break
        start = end
    return cores


def _split_long_core(
    start: float, end: float, max_sec: float
) -> list[tuple[float, float]]:
    if end - start <= max_sec:
        return [(start, end)]
    pieces: list[tuple[float, float]] = []
    cursor = start
    while cursor < end - 0.05:
        piece_end = min(end, cursor + max_sec)
        pieces.append((cursor, piece_end))
        cursor = piece_end
    return pieces


def _build_cores(
    intervals: list[tuple[float, float]],
    target_sec: float,
    max_sec: float,
    min_sec: float,
) -> list[tuple[float, float]]:
    cores: list[tuple[float, float]] = []
    current_start, current_end = intervals[0]

    for start, end in intervals[1:]:
        gap = start - current_end
        length = current_end - current_start
        would_exceed = end - current_start > max_sec
        long_pause = gap >= 2.0 and length >= min_sec
        reached_target = length >= target_sec and gap >= 0.4

        if would_exceed or long_pause or reached_target:
            cores.append((current_start, current_end))
            current_start, current_end = start, end
        else:
            current_end = max(current_end, end)

    cores.append((current_start, current_end))
    return cores


def build_chunks(
    speech_intervals: list[tuple[float, float]],
    duration: float,
    target_sec: float = 45.0,
    max_sec: float = 90.0,
    min_sec: float = 12.0,
    overlap_sec: float = 1.0,
) -> list[Chunk]:
    if duration <= 0:
        return []
    if max_sec <= 0 or target_sec <= 0 or min_sec < 0 or overlap_sec < 0:
        raise ValueError("chunk settings must be positive")
    if target_sec > max_sec:
        raise ValueError("target_sec cannot exceed max_sec")

    normalized = _normalize_intervals(speech_intervals, duration)
    if normalized:
        cores = _build_cores(normalized, target_sec, max_sec, min_sec)
        cores = [piece for core in cores for piece in _split_long_core(*core, max_sec)]
    else:
        cores = _fixed_cores(duration, max_sec)

    chunks: list[Chunk] = []
    for core_start, core_end in cores:
        extract_start = max(0.0, core_start - overlap_sec / 2)
        extract_end = min(duration, core_end + overlap_sec / 2)
        if extract_end - extract_start < 0.05:
            continue
        chunks.append(
            Chunk(
                index=len(chunks),
                core_start=core_start,
                core_end=core_end,
                extract_start=extract_start,
                extract_end=extract_end,
            )
        )
    return chunks
