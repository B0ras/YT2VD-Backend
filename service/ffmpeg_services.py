import subprocess
from pathlib import Path, PurePosixPath
import shutil


def _create_thumbnail(video_path: Path) -> bytes:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("FFmpeg must be installed to generate video thumbnails")

    last_error = "No video frame could be extracted"
    for seek_time in ("1", "0"):
        result = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                seek_time,
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-vf",
                "scale=320:-2",
                "-q:v",
                "3",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "pipe:1",
            ],
            capture_output=True,
            check=False,
            timeout=30,
        )
        if result.returncode == 0 and result.stdout:
            return result.stdout
        if result.stderr:
            last_error = result.stderr.decode("utf-8", errors="replace").strip()

    raise RuntimeError(f"FFmpeg could not generate a thumbnail: {last_error}")
