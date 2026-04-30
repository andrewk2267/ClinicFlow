from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import get_settings
from app.db.base import Base
from app.db.seed import seed_data
from app.db.session import SessionLocal, engine
from app.models import entities  # noqa: F401


settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_init_schema:
        Base.metadata.create_all(bind=engine)

    if settings.enable_demo_seed:
        db = SessionLocal()
        try:
            seed_data(db)
        finally:
            db.close()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=settings.static_dir), name="static")
app.include_router(router)
