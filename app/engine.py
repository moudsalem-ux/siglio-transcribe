"""Speech recognition adapter. Imports model dependencies only when needed."""
from pathlib import Path
from threading import Lock
from typing import Protocol

from .schemas import Segment, Transcript


class InvalidAudio(Exception):
    pass


class AudioTooLong(Exception):
    pass


class Engine(Protocol):
    def transcribe(self, path: Path, language: str | None) -> Transcript: ...


class WhisperEngine:
    def __init__(self, model: str = "small", device: str = "cpu",
                 compute_type: str = "int8", max_seconds: int = 900,
                 local_files_only: bool = False):
        self.model_name = model
        self.device = device
        self.compute_type = compute_type
        self.max_seconds = max_seconds
        self.local_files_only = local_files_only
        self._model = None
        self._lock = Lock()

    def transcribe(self, path: Path, language: str | None) -> Transcript:
        import av
        from faster_whisper import WhisperModel
        from faster_whisper.audio import decode_audio

        # Inspect the declared duration before decoding, then enforce the actual
        # decoded duration too. A malicious media file still needs process-level
        # resource limits in a production deployment.
        try:
            with av.open(str(path)) as media:
                if not media.streams.audio:
                    raise InvalidAudio("No audio stream")
                if media.duration and media.duration / av.time_base > self.max_seconds:
                    raise AudioTooLong()
            audio = decode_audio(str(path), sampling_rate=16000)
        except av.error.FFmpegError as exc:
            raise InvalidAudio("Cannot decode audio") from exc
        if not len(audio):
            raise InvalidAudio("Empty decoded audio")
        if len(audio) / 16000 > self.max_seconds:
            raise AudioTooLong()

        with self._lock:
            if self._model is None:
                self._model = WhisperModel(self.model_name, device=self.device,
                    compute_type=self.compute_type, local_files_only=self.local_files_only)
            segments, info = self._model.transcribe(
                audio, language=language, task="transcribe", beam_size=5,
                vad_filter=True, condition_on_previous_text=False,
            )
            result = [Segment(start=float(s.start), end=float(s.end), text=s.text.strip())
                      for s in segments]
        return Transcript(text=" ".join(s.text for s in result), language=info.language,
            language_probability=float(info.language_probability), duration_seconds=float(info.duration),
            segments=result, model=self.model_name)
