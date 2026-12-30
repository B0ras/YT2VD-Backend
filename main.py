from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from utils.config import get_settings
from routers.basic import router as basic_routers
from fastapi_keycloak_middleware import ExcludeRule, FastApiUser, KeycloakConfiguration, setup_keycloak_middleware, get_user
from routers.video import router as video_router

app = FastAPI()
config = get_settings()

excluded_routes = [
    ExcludeRule(path="/description", methods={"POST"}),
]

keycloack_config = KeycloakConfiguration(
    url=config.keycloack_url,
    realm=config.keycloack_realm,
    client_id=config.keycloack_client_id,
    client_secret=config.keycloack_client_secret,
)

setup_keycloak_middleware(
    app,
    keycloak_configuration=keycloack_config,
    exclude_patterns=excluded_routes
)

CLIENT_URL = config.client_url
if CLIENT_URL:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.client_url],
        allow_methods=["GET","PUT","POST","DELETE"],
        allow_headers=["*"],
    )

app.include_router(basic_routers)
app.include_router(video_router)