"""HTTP service: bounded uploads, ephemeral audio, no transcript persistence."""
import hmac
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import APIKeyHeader

from .engine import AudioTooLong, Engine, InvalidAudio, WhisperEngine
from .schemas import Transcript

logger = logging.getLogger(__name__)
ALLOWED = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm", ".mp4"}


def create_app(engine: Engine | None = None, *, api_key: str | None = None,
               max_bytes: int | None = None) -> FastAPI:
    secret = api_key if api_key is not None else os.getenv("SIGLIO_API_KEY", "")
    limit = max_bytes if max_bytes is not None else int(os.getenv("SIGLIO_MAX_UPLOAD_BYTES", "26214400"))
    if limit <= 0:
        raise ValueError("Upload limit must be positive")
    backend = engine if engine is not None else WhisperEngine(
        model=os.getenv("SIGLIO_MODEL", "small"), device=os.getenv("SIGLIO_DEVICE", "cpu"),
        compute_type=os.getenv("SIGLIO_COMPUTE_TYPE", "int8"),
        max_seconds=int(os.getenv("SIGLIO_MAX_AUDIO_SECONDS", "900")),
        local_files_only=os.getenv("SIGLIO_OFFLINE", "0") == "1")
    app = FastAPI(title="Siglio Transcribe", version="0.1.0",
                  description="Local-first Arabic and English transcription prototype")
    key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

    def authenticate(key: str | None = Depends(key_header)) -> None:
        if not secret:
            raise HTTPException(503, "Configure SIGLIO_API_KEY before transcribing")
        if key is None or not hmac.compare_digest(key.encode(), secret.encode()):
            raise HTTPException(401, "Invalid API key")

    @app.middleware("http")
    async def guard_request(request: Request, call_next):
        if request.method == "POST" and request.url.path == "/v1/transcribe":
            # Early rejection before multipart parsing; require a declared size
            # for this small prototype. Use a proxy body limit in production.
            raw = request.headers.get("content-length")
            if raw is None:
                return JSONResponse({"detail": "Content-Length required"}, status_code=411)
            try:
                size = int(raw)
                if size < 0:
                    raise ValueError()
            except ValueError:
                return JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)
            if size > limit + 65536:
                return JSONResponse({"detail": "Request too large"}, status_code=413)
            # Avoid parsing unauthenticated uploads at all.
            candidate = request.headers.get("x-api-key", "")
            if not secret:
                return JSONResponse({"detail": "Configure SIGLIO_API_KEY"}, status_code=503)
            if not hmac.compare_digest(candidate.encode(), secret.encode()):
                return JSONResponse({"detail": "Invalid API key"}, status_code=401)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home():
        return Path(__file__).with_name("index.html").read_text(encoding="utf-8")

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "siglio-transcribe", "model_ready": "not checked"}

    @app.post("/v1/transcribe", response_model=Transcript, dependencies=[Depends(authenticate)])
    def transcribe(file: UploadFile = File(...),
                   language: Literal["auto", "ar", "en"] = Form("auto")) -> Transcript:
        try:
            suffix = Path(file.filename or "").suffix.lower()
            if suffix not in ALLOWED:
                raise HTTPException(415, "Unsupported audio file extension")
            with TemporaryDirectory(prefix="siglio-") as directory:
                path = Path(directory) / ("audio" + suffix)
                total = 0
                with path.open("wb") as out:
                    while chunk := file.file.read(1024 * 1024):
                        total += len(chunk)
                        if total > limit:
                            raise HTTPException(413, "Audio exceeds upload limit")
                        out.write(chunk)
                if total == 0:
                    raise HTTPException(400, "Empty audio file")
                try:
                    return backend.transcribe(path, None if language == "auto" else language)
                except InvalidAudio:
                    raise HTTPException(422, "Audio could not be decoded") from None
                except AudioTooLong:
                    raise HTTPException(413, "Audio duration exceeds limit") from None
                except Exception as exc:
                    # No filenames, transcript, audio or exception payload in logs.
                    logger.warning("Transcription failed: %s", type(exc).__name__)
                    raise HTTPException(503, "Transcription backend unavailable or failed") from None
        finally:
            file.file.close()

    return app


app = create_app()
