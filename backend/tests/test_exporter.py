from app.services.exporter import to_json, to_srt, to_txt, to_vtt
from app.services.types import Segment


def test_srt_format():
    output = to_srt([Segment(0.0, 1.5, "hello")])

    assert output.startswith("1\n00:00:00,000 --> 00:00:01,500\nhello")
    assert output.endswith("\n")


def test_vtt_format():
    output = to_vtt([Segment(0.0, 1.5, "hello")])

    assert output.startswith("WEBVTT")
    assert "00:00:00.000 --> 00:00:01.500" in output
    assert "hello" in output


def test_txt_format():
    output = to_txt([Segment(3661.0, 3662.0, "hello")])

    assert output.startswith("[01:01:01] hello")


def test_json_format():
    output = to_json([Segment(0.0, 1.5, "hello")])

    assert '"start": 0.0' in output
    assert '"text": "hello"' in output
