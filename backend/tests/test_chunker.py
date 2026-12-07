import pytest
from app.services.chunker import build_chunks


def test_chunks_cover_speech_and_respect_max_length():
    chunks = build_chunks(
        [(0.0, 20.0), (22.0, 50.0), (52.0, 100.0)],
        duration=110.0,
        target_sec=30.0,
        max_sec=40.0,
        min_sec=10.0,
        overlap_sec=2.0,
    )

    assert chunks
    assert all(chunk.extract_end > chunk.extract_start for chunk in chunks)
    assert all(chunk.core_end - chunk.core_start <= 40.0001 for chunk in chunks)

    for start, end in [(0.0, 20.0), (22.0, 50.0), (52.0, 100.0)]:
        midpoint = (start + end) / 2
        assert any(
            chunk.core_start <= midpoint <= chunk.core_end for chunk in chunks
        )


def test_adjacent_chunks_overlap():
    chunks = build_chunks(
        [(0.0, 100.0)],
        duration=100.0,
        target_sec=30.0,
        max_sec=40.0,
        min_sec=10.0,
        overlap_sec=2.0,
    )

    assert len(chunks) >= 3
    for previous, following in zip(chunks, chunks[1:], strict=False):
        assert following.extract_start < previous.extract_end


def test_no_speech_falls_back_to_fixed_windows():
    chunks = build_chunks([], duration=25.0, target_sec=10.0, max_sec=10.0)

    assert len(chunks) == 3
    assert chunks[0].core_start == 0.0
    assert chunks[-1].core_end == 25.0


def test_empty_audio_returns_no_chunks():
    assert build_chunks([], duration=0.0) == []


def test_invalid_settings_raise():
    with pytest.raises(ValueError):
        build_chunks([(0.0, 10.0)], duration=10.0, target_sec=50.0, max_sec=20.0)
