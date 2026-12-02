import io
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import InvalidAudio, AudioTooLong
from app.main import create_app
from app.schemas import Segment, Transcript


def wav_bytes():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000)
        wav.writeframes(b"\x00\x00" * 160)
    return buf.getvalue()


class Stub:
    """Deterministic fixture, not a speech model."""
    path: Path | None = None
    language = None
    error = None

    def transcribe(self, path, language):
        self.path = path; self.language = language
        assert path.read_bytes() == wav_bytes()
        if self.error:
            raise self.error
        return Transcript(text="اختبار test", language="ar", language_probability=.8,
            duration_seconds=.01, segments=[Segment(start=0, end=.01, text="اختبار test")], model="test-double")


@pytest.fixture
def service():
    stub = Stub()
    return TestClient(create_app(stub, api_key="test-key", max_bytes=1024)), stub


def send(client, key="test-key", language="auto", filename="sample.wav", content=None):
    return client.post("/v1/transcribe", headers={"X-API-Key": key},
        files={"file": (filename, wav_bytes() if content is None else content, "audio/wav")}, data={"language": language})


def test_health(service):
    client, _ = service
    assert client.get("/health").json()["status"] == "ok"
    assert "Siglio" in client.get("/").text


def test_transcribe_and_cleanup(service):
    client, stub = service
    r = send(client, filename="../../sample.wav")
    assert r.status_code == 200
    assert r.json()["text"] == "اختبار test"
    assert r.json()["model"] == "test-double"
    assert r.headers["cache-control"] == "no-store"
    assert stub.language is None
    assert stub.path.name == "audio.wav" and not stub.path.exists()


def test_language_hint(service):
    client, stub = service
    assert send(client, language="ar").status_code == 200
    assert stub.language == "ar"


def test_bad_key(service):
    client, stub = service
    assert send(client, key="bad").status_code == 401
    assert stub.path is None


def test_unconfigured_key():
    assert send(TestClient(create_app(Stub(), api_key=""))).status_code == 503


@pytest.mark.parametrize("filename,content,language,status", [
    ("a.exe", b"test", "auto", 415), ("a.wav", b"", "auto", 400),
    ("a.wav", b"x" * 1025, "auto", 413), ("a.wav", wav_bytes(), "fr", 422),
    ("a.wav", b"x" * 70000, "auto", 413),
])
def test_reject_invalid_input(service, filename, content, language, status):
    client, stub = service
    assert send(client, filename=filename, content=content, language=language).status_code == status
    assert stub.path is None


@pytest.mark.parametrize("error,status", [(InvalidAudio(),422),(AudioTooLong(),413),(RuntimeError("sensitive"),503)])
def test_backend_failures_cleanup(service, error, status):
    client, stub = service; stub.error = error
    r = send(client)
    assert r.status_code == status and "sensitive" not in r.text
    assert not stub.path.exists()
