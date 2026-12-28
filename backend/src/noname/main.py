from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import HttpUrl

from noname.v1 import api, config, database, schemas, services

scheduler = AsyncIOScheduler()


async def run_delete_expired_access_tokens():
    async with asynccontextmanager(database.get_db)() as db:
        await services.delete_expired_access_tokens(db)


async def run_delete_expired_refresh_tokens():
    async with asynccontextmanager(database.get_db)() as db:
        await services.delete_expired_refresh_tokens(db)


async def run_get_dashboards():
    async with asynccontextmanager(database.get_db)() as db:
        await services.get_dashboards(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(
        func=run_delete_expired_access_tokens,
        trigger="interval",
        minutes=60,
        id="delete_expired_access_tokens",
        replace_existing=True,
    )
    scheduler.add_job(
        func=run_delete_expired_refresh_tokens,
        trigger="cron",
        hour=3,
        minute=30,
        timezone=config.settings.timezone,
        id="delete_expired_refresh_tokens",
        replace_existing=True,
    )
    scheduler.add_job(
        func=run_get_dashboards,
        trigger="interval",
        seconds=30,
        id="get_dashboards",
        replace_existing=True,
    )
    scheduler.start()

    yield

    scheduler.shutdown()


app = FastAPI(
    title="Noname", description="Description.", version="1.0.0", lifespan=lifespan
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
