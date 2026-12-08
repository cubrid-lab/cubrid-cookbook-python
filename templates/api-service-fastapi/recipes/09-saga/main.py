# pyright: basic
from contextlib import asynccontextmanager

from fastapi import FastAPI

try:
    from . import models  # noqa: F401  registers the saga tables on Base
    from .database import Base, engine
    from .routes import router
except ImportError:
    import models  # noqa: F401  registers the saga tables on Base
    from database import Base, engine
    from routes import router


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create any missing saga table before the first request. create_all checks
    # for each table first, so existing tables and their rows are left as they are.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="FastAPI Saga Recipe", lifespan=lifespan)
app.include_router(router)
