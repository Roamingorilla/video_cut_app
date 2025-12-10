from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
from pathlib import Path

from routes import process, auth, tokens, download, subtitle_options
from config import settings
from firebase_config import initialize_firebase

# Create necessary directories
Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.DOWNLOAD_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.TEMP_DIR).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    print("🚀 Starting YouTube Shorts Generator API...")
    initialize_firebase()
    print("✅ Firebase initialized")
    
    # Load AI models
    print("🤖 Loading AI models...")
    # Models will be lazy-loaded on first use to reduce startup time
    
    yield
    
    # Shutdown
    print("👋 Shutting down...")


app = FastAPI(
    title="YouTube Shorts Generator API",
    description="AI-powered API for generating viral YouTube Shorts from any video",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(process.router, prefix="/api", tags=["Processing"])
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(tokens.router, prefix="/api/tokens", tags=["Tokens"])
app.include_router(download.router, prefix="/api/download", tags=["Download"])
app.include_router(subtitle_options.router, prefix="/api", tags=["Subtitle Options"])

# Mount static files for downloads
app.mount("/downloads", StaticFiles(directory=settings.DOWNLOAD_DIR), name="downloads")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "YouTube Shorts Generator API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "firebase": "connected",
        "storage": {
            "upload_dir": os.path.exists(settings.UPLOAD_DIR),
            "download_dir": os.path.exists(settings.DOWNLOAD_DIR),
            "temp_dir": os.path.exists(settings.TEMP_DIR)
        }
    }


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, job_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[job_id] = websocket

    def disconnect(self, job_id: str):
        if job_id in self.active_connections:
            del self.active_connections[job_id]

    async def send_progress(self, job_id: str, data: dict):
        if job_id in self.active_connections:
            try:
                await self.active_connections[job_id].send_json(data)
            except Exception as e:
                print(f"Error sending progress: {e}")
                self.disconnect(job_id)


manager = ConnectionManager()


@app.websocket("/ws/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time progress updates"""
    await manager.connect(job_id, websocket)
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(job_id)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc),
            "type": type(exc).__name__
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development"
    )
