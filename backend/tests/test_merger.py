from app.services.chunker import Chunk
from app.services.merger import ChunkResult, merge_chunk_results
from app.services.types import Segment, Word


def _chunk(index: int, core_start: float, core_end: float, overlap: float = 1.0) -> Chunk:
    return Chunk(
        index=index,
        core_start=core_start,
        core_end=core_end,
        extract_start=max(0.0, core_start - overlap / 2),
        extract_end=core_end + overlap / 2,
    )


def test_overlap_word_is_kept_once():
    first = _chunk(0, 0.0, 10.0)
    second = _chunk(1, 10.0, 20.0)

    first_segments = [
        Segment(0.0, 2.0, "hello world", [Word(0.0, 1.0, "hello"), Word(1.0, 2.0, " world")]),
        Segment(9.0, 10.0, "again", [Word(9.0, 10.0, " again")]),
    ]
    second_segments = [
        Segment(0.0, 2.0, "again next", [Word(0.0, 1.0, " again"), Word(1.0, 2.0, " next")])
    ]

    merged = merge_chunk_results(
        [
            ChunkResult(chunk=first, segments=first_segments),
            ChunkResult(chunk=second, segments=second_segments),
        ]
    )

    text = " ".join(segment.text for segment in merged)
    assert text.count("again") == 1
    assert "hello" in text
    assert "next" in text
    assert all(merged[i].end <= merged[i + 1].start + 0.001 for i in range(len(merged) - 1))


def test_word_crossing_cut_is_not_split():
    first = _chunk(0, 0.0, 10.0)
    second = _chunk(1, 10.0, 20.0)

    first_segments = [
        Segment(5.0, 10.2, "boundary", [Word(5.0, 10.2, " boundary")])
    ]
    second_segments = [
        Segment(0.0, 0.2, "boundary", [Word(0.0, 0.2, " boundary")]),
        Segment(0.2, 2.0, "after", [Word(0.2, 2.0, " after")]),
    ]

    merged = merge_chunk_results(
        [
            ChunkResult(chunk=first, segments=first_segments),
            ChunkResult(chunk=second, segments=second_segments),
        ]
    )

    text = " ".join(segment.text for segment in merged)
    assert text.count("boundary") == 1
    assert "after" in text


def test_segment_midpoint_fallback_without_words():
    first = _chunk(0, 0.0, 10.0)
    second = _chunk(1, 10.0, 20.0)

    merged = merge_chunk_results(
        [
            ChunkResult(
                chunk=first,
                segments=[Segment(0.0, 8.0, "first part")],
            ),
            ChunkResult(
                chunk=second,
                segments=[Segment(0.0, 2.0, "second part")],
            ),
        ]
    )

    assert [segment.text for segment in merged] == ["first part", "second part"]


def test_consecutive_duplicate_text_is_merged():
    chunk = _chunk(0, 0.0, 10.0)
    merged = merge_chunk_results(
        [
            ChunkResult(
                chunk=chunk,
                segments=[
                    Segment(0.0, 2.0, "same text"),
                    Segment(2.0, 4.0, "same text"),
                ],
            )
        ]
    )

    assert len(merged) == 1
    assert merged[0].end == 4.0
