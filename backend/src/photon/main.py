from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import HttpUrl

from photon.v1 import api, config, schemas, services

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(
        func=services.delete_expired_access_tokens,
        trigger="interval",
        minutes=60,
        id="delete_expired_access_tokens",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        func=services.delete_expired_refresh_tokens,
        trigger="cron",
        hour=3,
        minute=30,
        timezone=config.settings.timezone,
        id="delete_expired_refresh_tokens",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        func=services.update_datacom_dashboards,
        trigger="interval",
        seconds=60,
        id="update_datacom_dashboards",
        replace_existing=True,
        max_instances=2,
        coalesce=True,
    )
    scheduler.add_job(
        func=services.update_fiberhome_dashboards,
        trigger="interval",
        seconds=60,
        id="update_fiberhome_dashboards",
        replace_existing=True,
        max_instances=2,
        coalesce=True,
    )
    scheduler.add_job(
        func=services.update_vsol_dashboards,
        trigger="interval",
        seconds=60,
        id="update_vsol_dashboards",
        replace_existing=True,
        max_instances=2,
        coalesce=True,
    )
    scheduler.start()

    yield

    scheduler.shutdown()


app = FastAPI(
    title="Photon API",
    description="Backend REST API powering the Nexus full-stack network management and automation platform. Built to unify monitoring, diagnostics, and configuration across multi-vendor instrastructure (OLTs, routers, and switches).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    middleware_class=CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router=api.api_v1_router)


@app.get(path="/", summary="Get API metadata and documentation links.")
def root(request: Request) -> schemas.RootOutSchema:
    """
    Return basic API metadata and absolute documentation URLs.

    Builds the URLs for the interactive Swagger UI and ReDoc interfaces from the incoming request's base URL so they remain correct regardless of the host or reverse proxy used to access the API.
    """
    title = app.title
    description = app.description
    base_url = str(request.base_url).rstrip("/")
    docs_url = HttpUrl(base_url + str(app.docs_url))
    redoc_url = HttpUrl(base_url + str(app.redoc_url))
    return schemas.RootOutSchema(
        title=title, description=description, docs_url=docs_url, redoc_url=redoc_url
    )
