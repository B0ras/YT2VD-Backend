# YT2VD Backend

FastAPI service for authenticated video uploads, YouTube downloads, video
storage, and Whisper transcription. Video objects are stored in MinIO under
the authenticated user's ID. Keycloak validates access tokens for protected
API routes.

## Requirements

- Python 3.12
- FFmpeg
- MinIO
- A Keycloak realm and confidential client for the API

The Dockerfile installs FFmpeg. Whisper downloads its `base` model the first
time a transcription is requested.

## Local setup

Create and activate a virtual environment, install dependencies, and prepare
the environment file:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with the addresses and credentials for your services. All of these
settings are required unless noted:

| Variable | Purpose |
| --- | --- |
| `CLIENT_URL` | Frontend origin allowed by CORS |
| `MINIO_URL` | MinIO endpoint reachable from the backend, in `host:port` form |
| `MINIO_PUBLIC_URL` | Optional MinIO endpoint reachable by browsers; omit to use `MINIO_URL` |
| `MINIO_REGION` | Optional MinIO region; defaults to `us-east-1` |
| `MINIO_KEY` | MinIO access key |
| `MINIO_SECRET` | MinIO secret key |
| `MINIO_EVENT_NAME` | MinIO notification target ARN, for example `arn:minio:sqs::Dev:amqp` |
| `KEYCLOACK_URL` | Keycloak base URL reachable by the backend |
| `KEYCLOACK_REALM` | Keycloak realm name |
| `KEYCLOACK_CLIENT_ID` | Keycloak API client ID |
| `KEYCLOACK_CLIENT_SECRET` | Keycloak API client secret |
| `DEBUG` | Optional debug flag; defaults to `False` |

The `KEYCLOACK_*` spelling is intentional: these are the environment variable
names used by the current application configuration.

Run the API locally:

```sh
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

FastAPI's interactive API documentation is available at
`http://localhost:8000/docs`.

## API routes

All routes except `POST /description` require a Keycloak bearer token.

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/upload` | Upload a video as multipart form data (`file`, `video-title`) |
| `POST` | `/yt` | Download a YouTube video; JSON body: `{"url":"https://..."}` |
| `GET` | `/videos` | List the signed-in user's videos |
| `GET` | `/video/{video_tag}` | Get a video and its metadata |
| `GET` | `/video/{video_tag}/url` | Get a temporary playback URL |
| `DELETE` | `/video` | Delete a video; JSON body: `{"title":"..."}` |
| `POST` | `/description` | Transcribe a stored video; JSON body: `{"bucket":"...","video_name":"..."}` |

In deployments that route requests under `/api`, the reverse proxy may expose
these paths with an `/api` prefix and remove it before forwarding to FastAPI.

## Docker

Build the image from this directory:

```sh
docker build -t yt2vd-api:latest .
```

The image starts Uvicorn on port `8000`. Supply the required settings as
container environment variables (or through your deployment's secret
management); do not put production credentials in source control.
