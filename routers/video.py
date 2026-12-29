from fastapi_keycloak_middleware import FastApiUser, get_user
from starlette.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, Request
from service.minio_storage import delete_object, get_user_video, get_user_videos

router = APIRouter()

@router.get("/videos")
async def get_videos(user: FastApiUser = Depends(get_user)):
    return await run_in_threadpool(get_user_videos, user.user_id)

@router.delete("/video")
async def delete_video(request: Request, user: FastApiUser = Depends(get_user)):
    return await run_in_threadpool(delete_object, user.user_id, request.body)

@router.get("/video/{video_tag}")
async def get_video(video_tag, user:FastApiUser = Depends(get_user)):
    return await run_in_threadpool(get_user_video, user.user_id, video_tag)

