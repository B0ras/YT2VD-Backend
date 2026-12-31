from datetime import timedelta
from io import BytesIO
import mimetypes
import os
from pathlib import Path, PurePosixPath
import shutil
from tempfile import NamedTemporaryFile
from typing import BinaryIO

from minio import Minio
from minio.commonconfig import Tags 
from minio.error import S3Error
from minio.notificationconfig import QueueConfig
from starlette.datastructures import UploadFile

from utils.config import get_settings

_MINIO_EVENT_ARN = get_settings().minio_event_name
_OBJECT_CREATED_EVENT = "s3:ObjectCreated:*"


def _create_client(endpoint: str | None = None, region: str | None = None) -> Minio:
    settings=get_settings()
    access_key = settings.minio_key
    secret_key = settings.minio_secret
    if not access_key or not secret_key:
        raise RuntimeError("MINIO_ACCESS_KEY and MINIO_SECRET_KEY must be configured")

    return Minio(
        endpoint or settings.minio_url,
        access_key=access_key,
        secret_key=secret_key,
        secure=False,
        region=region,
    )

def _create_presigned_client() -> Minio:
    settings = get_settings()
    return _create_client(settings.minio_public_url, settings.minio_region)


def _ensure_bucket(client: Minio, bucket: str) -> None:
    if not client.bucket_exists(bucket):
        try:
            client.make_bucket(bucket)
        except S3Error as error:
            if error.code not in {"BucketAlreadyExists", "BucketAlreadyOwnedByYou"}:
                raise

    notification = client.get_bucket_notification(bucket)
    if any(
        config.queue == _MINIO_EVENT_ARN
        and _OBJECT_CREATED_EVENT in config.events
        for config in notification.queue_config_list
    ):
        return

    notification.queue_config_list.append(
        QueueConfig(
            events=[_OBJECT_CREATED_EVENT],
            config_id="Test",
            queue=_MINIO_EVENT_ARN,
        )
    )
    client.set_bucket_notification(bucket, notification)


def _upload_video(
    stream: BinaryIO,
    filename: str,
    content_type: str,
    bucket: str = "yt2vd-videos",
) -> tuple[str, str]:

    stream.seek(0, os.SEEK_END)
    file_size = stream.tell()
    stream.seek(0)

    client = _create_client()
    _ensure_bucket(client, bucket)

    object_name = filename
    tags = Tags(for_object=True)
    tags["type"] = "video"
    
    

    client.put_object(
        bucket,
        object_name,
        stream,
        file_size,
        content_type=content_type,
        tags=tags
    )

    return bucket, object_name


def upload_video(name: str, upload: UploadFile, bucket: str) -> tuple[str, str]:
    return _upload_video(
        upload.file,
        name,
        upload.content_type or "application/octet-stream",
        bucket
    )


def upload_video_path(path: Path, bucket: str="yt2vd-videos") -> tuple[str, str]:
    content_type, _ = mimetypes.guess_type(path.name)
    with path.open("rb") as stream:
        return _upload_video(
            stream,
            path.name,
            content_type or "application/octet-stream",
            bucket=bucket
        )

def get_user_videos(bucket: str) -> list[dict[str, str | None]]:
    client = _create_client()
    presigned_client = _create_presigned_client()
    _ensure_bucket(client, bucket)
    objects = client.list_objects(bucket_name=bucket, recursive=True)
    videos = []
    for obj in objects:
        # if obj.object_name is None or obj.is_dir:
        #     continue
        video_path = PurePosixPath(obj.object_name)
        if video_path.suffix.lower() in {".txt", ".jpg"}:
            continue

        description_name = video_path.with_suffix(".txt").as_posix()

        thumbnail_name = video_path.with_suffix(".jpg").as_posix()
        thumbnail_url = presigned_client.presigned_get_object(
            bucket_name=bucket,
            object_name=thumbnail_name,
            expires=timedelta(minutes=1),
        )

        videos.append({
            "object_name": obj.object_name,
            "description": get_file_description(client, bucket, description_name),
            "thumbnail_url": thumbnail_url,
            "etag": obj.etag,
        })

    return videos

def delete_object(bucket: str, video: str) -> bool:
    client = _create_client()
    video_path = PurePosixPath(video)
    for object_name in (
        video_path.as_posix(),
        video_path.with_suffix(".txt").as_posix(),
        video_path.with_suffix(".jpg").as_posix(),
    ):
        try:
            client.remove_object(bucket_name=bucket, object_name=object_name)
        except S3Error as e:
            continue  # Ignore errors for missing objects
    return True

def get_user_video(bucket: str, video_tag: str):
    client = _create_client()
    presigned_client = _create_presigned_client()
    objects = client.list_objects(bucket, recursive=True)

    for obj in objects:
        if obj.etag == video_tag:
            video_path = PurePosixPath(obj.object_name)
            description = get_file_description(client, bucket,video_path.with_suffix(".txt").as_posix())
            thumbnail_name = video_path.with_suffix(".jpg").as_posix()
            thumbnail_url = presigned_client.presigned_get_object(
                bucket_name=bucket,
                object_name=thumbnail_name,
                expires=timedelta(minutes=1),
            )
            return {
            "object_name": obj.object_name,
            "description": description,
            "thumbnail_url": thumbnail_url,
            "video_url": presigned_client.presigned_get_object(
                bucket_name=bucket,
                object_name=obj.object_name,
                expires=timedelta(hours=1),
            ),
            }

def get_file_description(client: Minio, bucket: str, description_name: str):
    try:
        description_response = client.get_object(bucket, description_name)
        return description_response.read().decode("utf-8")
    except S3Error as e:
        print(f"Error retrieving description for {description_name}: {e}")
    return "No description Found"