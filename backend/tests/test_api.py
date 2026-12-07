import json

from app.services import pipeline


def _fake_extract_audio(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(b"RIFF")


def _fake_probe_duration(path):
    return 10.0


def _fake_detect_speech(path, noise_db=-35.0, min_silence=0.35):
    return [(0.0, 10.0)]


def _fake_extract_chunk(src, dst, start, end):
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(b"RIFF")


def test_upload_and_transcript(client, monkeypatch):
    monkeypatch.setattr(pipeline, "extract_audio", _fake_extract_audio)
    monkeypatch.setattr(pipeline, "probe_duration", _fake_probe_duration)
    monkeypatch.setattr(pipeline, "detect_speech_intervals", _fake_detect_speech)
    monkeypatch.setattr(pipeline, "extract_chunk", _fake_extract_chunk)

    response = client.post(
        "/api/jobs",
        files={"file": ("sample.wav", b"fake audio bytes", "audio/wav")},
        data={"language": "en"},
    )

    assert response.status_code == 201
    created = response.json()
    assert created["status"] == "completed"

    transcript = client.get(f"/api/jobs/{created['id']}/transcript")
    assert transcript.status_code == 200
    payload = transcript.json()
    assert payload["job"]["status"] == "completed"
    assert payload["segments"]
    assert "fake transcript" in payload["segments"][0]["text"]

    exported = client.get(f"/api/jobs/{created['id']}/export?format=srt")
    assert exported.status_code == 200
    assert "-->" in exported.text

    exported_json = client.get(f"/api/jobs/{created['id']}/export?format=json")
    assert exported_json.status_code == 200
    assert exported_json.headers["content-type"].startswith("application/json")
    assert json.loads(exported_json.text)[0]["text"]


def test_auto_detected_language_is_stored(client, monkeypatch):
    monkeypatch.setattr(pipeline, "extract_audio", _fake_extract_audio)
    monkeypatch.setattr(pipeline, "probe_duration", _fake_probe_duration)
    monkeypatch.setattr(pipeline, "detect_speech_intervals", _fake_detect_speech)
    monkeypatch.setattr(pipeline, "extract_chunk", _fake_extract_chunk)

    response = client.post(
        "/api/jobs",
        files={"file": ("sample.wav", b"fake audio bytes", "audio/wav")},
    )

    assert response.status_code == 201
    created = response.json()
    job = client.get(f"/api/jobs/{created['id']}").json()
    assert job["status"] == "completed"
    assert job["language"] == "en"


def test_rejects_unsupported_extension(client):
    response = client.post(
        "/api/jobs",
        files={"file": ("sample.exe", b"x", "application/octet-stream")},
    )

    assert response.status_code == 400


def test_missing_job_returns_404(client):
    response = client.get("/api/jobs/does-not-exist")

    assert response.status_code == 404
