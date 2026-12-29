from pathlib import Path
from tempfile import TemporaryDirectory
from service.minio_storage import upload_video_path
import yt_dlp

def _download_and_upload(url: str, bucket_name: str) -> tuple[str, str]:
    with TemporaryDirectory() as temp_dir:
        ydl_options = {
            "format": "bestvideo[height<=480]+bestaudio/best[height<=480]",
            "noplaylist": True,
            "outtmpl": str(Path(temp_dir) / "%(title)s.%(ext)s"),
            "quiet": True,
            "writethumbnail": True,
            "postprocessors": [
                {"key": "FFmpegThumbnailsConvertor", "format": "jpg"},
            ],
        }
        with yt_dlp.YoutubeDL(ydl_options) as ydl:
            info = ydl.extract_info(url, download=True)
            if not isinstance(info, dict):
                raise RuntimeError("yt-dlp did not return video information")
            video_filename = ydl.prepare_filename(info)

        video_path = Path(video_filename)
        if not video_path.is_file():
            raise RuntimeError("yt-dlp completed without producing a video file")

        # thumbnail_path = video_path.with_suffix(".jpg")
        # if not thumbnail_path.is_file():
        #     raise RuntimeError("yt-dlp completed without producing a JPG thumbnail")

        return upload_video_path(video_path, bucket_name)
