from pydantic import BaseModel, field_validator
from urllib.parse import urlsplit


class YouTubeRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def validate_youtube_url(cls, value: str) -> str:
        parsed_url = urlsplit(value)
        if parsed_url.scheme not in {"http", "https"} or parsed_url.hostname not in {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "music.youtube.com",
            "youtu.be",
        }:
            raise ValueError("URL must point to a YouTube video")
        return value


class DeleteVideoRequest(BaseModel):
    title: str
