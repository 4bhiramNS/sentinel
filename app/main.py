from fastapi import FastAPI

app = FastAPI(title="Sentinel",version="0.1.0", description="Sentinel is a powerful tool for monitoring your APIs.")

@app.get("/")
async def root():
    return {
        "message": "Welcome to Sentinel! This is a powerful tool for monitoring your APIs.",
        "version": "0.1.0"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "Sentinel is running smoothly"
    }