from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import auth, models, posts  # noqa: F401  (models registers the tables)
from app.database import Base, engine
from app.security import get_secret


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_secret()
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Piazza API", version="1.1.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(posts.topics_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = [
        {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.get("/health")
def health():
    return {"status": "ok"}