
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.monitors import router as monitors_router
from app.services.scheduler import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    await scheduler.start()
    yield
    await scheduler.stop()


app = FastAPI(
    title="Sentinel",
    description="Sentinel is a powerful tool for monitoring your APIs",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(monitors_router)


@app.get("/")
async def root():
    return {
        "message": "Welcome to Sentinel! This is a powerful tool for monitoring your APIs.",
        "version": "0.1.0",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Sentinel is running smoothly",
    }
