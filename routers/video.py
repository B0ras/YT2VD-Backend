from fastapi_keycloak_middleware import FastApiUser, get_user
from starlette.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from service.minio_storage import delete_object, get_user_video, get_user_videos

router = APIRouter()


class DeleteVideoRequest(BaseModel):
    title: str


@router.get("/videos")
async def get_videos(user: FastApiUser = Depends(get_user)):
    return await run_in_threadpool(get_user_videos, user.user_id)

@router.delete("/video")
async def delete_video(data: DeleteVideoRequest, user: FastApiUser = Depends(get_user)):
    return await run_in_threadpool(delete_object, user.user_id, data.title)

@router.get("/video/{video_tag}")
async def get_video(video_tag, user:FastApiUser = Depends(get_user)):
    return await run_in_threadpool(get_user_video, user.user_id, video_tag)

@router.get("/video/{video_tag}/url")
async def get_video_url(video_tag, user: FastApiUser = Depends(get_user)):
    video_data = await run_in_threadpool(get_user_video, user.user_id, video_tag)
    if not video_data:
        return {"error": "Video not found"}
    return {"video_url": video_data.get("video_url")}
