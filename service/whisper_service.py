from functools import lru_cache
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import TypedDict

import whisper

from service.minio_storage import _create_client


class TranscriptionResult(TypedDict):
    transcription: str


@lru_cache(maxsize=1)
def _load_model():
    load_model = getattr(whisper, "load_model", None)
    if not callable(load_model):
        raise RuntimeError(
            "OpenAI Whisper is unavailable; install the openai-whisper package."
        )
    return load_model("base")


def get_transcription(bucket: str, object_name: str) -> TranscriptionResult:
    client = _create_client()
    object_suffix = PurePosixPath(object_name).suffix or ".mp4"
    print("Whisper Run")
    with TemporaryDirectory() as temp_dir:
        video_path = Path(temp_dir) / f"source{object_suffix}"
        client.fget_object(bucket, object_name, str(video_path))
        result = _load_model().transcribe(str(video_path))

    return {"transcription": result["text"].strip()}