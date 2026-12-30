from pathlib import Path

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from models.yt_models import YouTubeRequest
from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from service.whisper_service import get_transcription
from service.yt_service import _download_and_upload
import yt_dlp
from service.minio_storage import upload_video
from fastapi_keycloak_middleware import FastApiUser, get_user

class Data(BaseModel):
    video_name: str
    bucket: str


router = APIRouter()

@router.post('/upload')
async def upload_file(request: Request, user: FastApiUser = Depends(get_user)):
    form = await request.form()
    file = form.get("file")
    if not isinstance(file, UploadFile):
        raise HTTPException(status_code=400, detail="No video file provided")
    title = form.get("video-title") + Path(file.filename or "").suffix
    try:
        bucket, object_name = await run_in_threadpool(upload_video, title, file, user.user_id)
    finally:
        await file.close()
    return {"bucket": bucket, "object_name": object_name}

@router.post("/yt")
async def download_yt(request: YouTubeRequest, user: FastApiUser = Depends(get_user)):
    try:
        bucket, object_name = await run_in_threadpool(_download_and_upload, request.url, user.user_id)
    except yt_dlp.utils.DownloadError as error:
        raise HTTPException(status_code=502, detail=f"Failed to download YouTube video: {error}") from error
    return {"bucket": bucket, "object_name": object_name}

@router.post("/description")
async def get_description(data: Data):
    print(data)
    video_name = data.video_name
    bucket = data.bucket
    return await run_in_threadpool(get_transcription, bucket, video_name)