from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ..config import settings
from .types import Segment, TranscriptionResult, Word


class Transcriber(Protocol):
    def transcribe(
        self, audio_path: Path, language: str | None = None
    ) -> TranscriptionResult: ...


class FakeTranscriber:
    """Deterministic stand-in for UI work and tests."""

    def transcribe(
        self, audio_path: Path, language: str | None = None
    ) -> TranscriptionResult:
        return TranscriptionResult(
            language=language or "en",
            segments=[Segment(start=0.0, end=4.0, text="fake transcript", words=[])],
        )


class FasterWhisperTranscriber:
    def __init__(self) -> None:
        self._model = None

    def _load(self):
        from faster_whisper import WhisperModel

        device = settings.whisper_device
        if device == "auto":
            try:
                import ctranslate2

                device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                device = "cpu"

        compute_type = settings.whisper_compute_type
        if device == "cuda" and compute_type == "int8":
            compute_type = "int8_float16"

        self._model = WhisperModel(
            settings.whisper_model,
            device=device,
            compute_type=compute_type,
            cpu_threads=settings.whisper_cpu_threads,
            num_workers=1,
        )
        return self._model

    def transcribe(
        self, audio_path: Path, language: str | None = None
    ) -> TranscriptionResult:
        model = self._model or self._load()
        segments, info = model.transcribe(
            str(audio_path),
            language=language,
            beam_size=settings.whisper_beam_size,
            word_timestamps=True,
            vad_filter=False,
        )

        output: list[Segment] = []
        for segment in segments:
            words = [
                Word(start=float(word.start), end=float(word.end), text=word.word)
                for word in (segment.words or [])
            ]
            output.append(
                Segment(
                    start=float(segment.start),
                    end=float(segment.end),
                    text=segment.text.strip(),
                    words=words,
                )
            )
        return TranscriptionResult(language=info.language, segments=output)


_transcriber: Transcriber | None = None


def get_transcriber() -> Transcriber:
    global _transcriber
    if _transcriber is None:
        _transcriber = (
            FakeTranscriber()
            if settings.transcriber == "fake"
            else FasterWhisperTranscriber()
        )
    return _transcriber
