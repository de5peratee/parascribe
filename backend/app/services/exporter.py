from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Protocol


class SegmentLike(Protocol):
    start: float
    end: float
    text: str


def _clean(text: str) -> str:
    return " ".join(text.split())


def _srt_time(seconds: float) -> str:
    total_ms = max(0, round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _vtt_time(seconds: float) -> str:
    total_ms = max(0, round(seconds * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def to_srt(segments: Sequence[SegmentLike]) -> str:
    blocks: list[str] = []
    for index, segment in enumerate(segments, start=1):
        text = _clean(segment.text)
        if not text:
            continue
        blocks.append(
            f"{index}\n{_srt_time(segment.start)} --> {_srt_time(segment.end)}\n{text}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(segments: Sequence[SegmentLike]) -> str:
    blocks = ["WEBVTT"]
    for segment in segments:
        text = _clean(segment.text)
        if not text:
            continue
        blocks.append(
            f"{_vtt_time(segment.start)} --> {_vtt_time(segment.end)}\n{text}"
        )
    return "\n\n".join(blocks) + "\n"


def to_txt(segments: Sequence[SegmentLike]) -> str:
    lines: list[str] = []
    for segment in segments:
        text = _clean(segment.text)
        if not text:
            continue
        lines.append(f"[{_vtt_time(segment.start)[:8]}] {text}")
    return "\n".join(lines) + ("\n" if lines else "")


def to_json(segments: Sequence[SegmentLike]) -> str:
    payload = [
        {
            "start": round(segment.start, 3),
            "end": round(segment.end, 3),
            "text": _clean(segment.text),
            "speaker": getattr(segment, "speaker", None),
        }
        for segment in segments
        if _clean(segment.text)
    ]
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def export(segments: Sequence[SegmentLike], fmt: str) -> str:
    fmt = fmt.lower()
    if fmt == "srt":
        return to_srt(segments)
    if fmt == "vtt":
        return to_vtt(segments)
    if fmt == "txt":
        return to_txt(segments)
    if fmt == "json":
        return to_json(segments)
    raise ValueError(f"unsupported format: {fmt}")
