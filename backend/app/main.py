
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth import router as auth_router
from app.database import Base, engine, get_db
from app.events import router as events_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    if get_db not in app.dependency_overrides:
        Base.metadata.create_all(bind=engine)

    yield


app = FastAPI(
    title="Event Ticket Booking System",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", status_code=200)
def health_check():
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(events_router)
