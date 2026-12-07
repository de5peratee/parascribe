from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path


class AudioError(RuntimeError):
    pass


FFMPEG = "ffmpeg"
FFPROBE = "ffprobe"

_SILENCE_START = re.compile(r"silence_start:\s*([0-9]+(?:\.[0-9]+)?)")
_SILENCE_END = re.compile(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)")


def _binary(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise AudioError(f"{name} is not installed or not on PATH")
    return path


def _run(command: list[str], timeout: int = 900) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise AudioError(f"binary not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise AudioError(f"command timed out after {timeout}s: {command[0]}") from exc

    if result.returncode != 0:
        tail = (result.stderr or "").strip()[-1500:]
        raise AudioError(f"command failed with code {result.returncode}: {tail}")
    return result


def extract_audio(src: Path, dst: Path) -> None:
    if not src.exists():
        raise AudioError(f"source file does not exist: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [
            _binary(FFMPEG),
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src),
            "-vn",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(dst),
        ]
    )


def probe_duration(path: Path) -> float:
    result = _run(
        [
            _binary(FFPROBE),
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        ]
    )
    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise AudioError(f"could not read duration from {path}") from exc


def detect_speech_intervals(
    path: Path,
    noise_db: float = -35.0,
    min_silence: float = 0.35,
) -> list[tuple[float, float]]:
    duration = probe_duration(path)
    result = _run(
        [
            _binary(FFMPEG),
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            f"silencedetect=noise={noise_db}dB:d={min_silence}",
            "-f",
            "null",
            "-",
        ]
    )

    silences: list[tuple[float, float]] = []
    current_start: float | None = None
    for line in result.stderr.splitlines():
        start_match = _SILENCE_START.search(line)
        if start_match:
            current_start = float(start_match.group(1))
            continue
        end_match = _SILENCE_END.search(line)
        if end_match and current_start is not None:
            silences.append((current_start, float(end_match.group(1))))
            current_start = None

    if current_start is not None:
        silences.append((current_start, duration))

    speech: list[tuple[float, float]] = []
    previous_end = 0.0
    for start, end in silences:
        start = max(0.0, min(start, duration))
        end = max(0.0, min(end, duration))
        if start - previous_end > 0.05:
            speech.append((previous_end, start))
        previous_end = max(previous_end, end)

    if previous_end < duration - 0.05:
        speech.append((previous_end, duration))
    return speech


def extract_chunk(src: Path, dst: Path, start: float, end: float) -> None:
    if end <= start:
        raise AudioError(f"invalid chunk range: {start}..{end}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [
            _binary(FFMPEG),
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{start:.3f}",
            "-t",
            f"{end - start:.3f}",
            "-i",
            str(src),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(dst),
        ]
    )
