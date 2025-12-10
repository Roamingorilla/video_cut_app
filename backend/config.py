from pydantic_settings import BaseSettings
from typing import List, Union
from pydantic import field_validator
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Environment
    ENVIRONMENT: str = "development"
    
    # Firebase
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-credentials.json"
    
    # Google Gemini
    GEMINI_API_KEY: str = ""
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # File paths
    UPLOAD_DIR: str = "./uploads"
    DOWNLOAD_DIR: str = "./downloads"
    TEMP_DIR: str = "./temp"
    
    # YouTube
    YOUTUBE_COOKIES_PATH: str = "./youtube_cookies.txt"
    
    # CORS
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://your-app.vercel.app"
    ]
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(',')]
        return v
    
    # Processing settings
    MAX_VIDEO_DURATION: int = 7200  # 2 hours in seconds
    MIN_CLIP_DURATION: int = 20
    MAX_CLIP_DURATION: int = 60
    DEFAULT_NUM_CLIPS: int = 5
    
    # Token costs
    BASE_TOKEN_COST: int = 20
    TOKEN_COST_PER_MINUTE: int = 2
    
    # File retention
    FILE_RETENTION_DAYS: int = 1
    
    # Model settings
    WHISPER_MODEL: str = "base"  # tiny, base, small, medium, large
    FACE_DETECTION_CONFIDENCE: float = 0.5
    
    # Video processing
    OUTPUT_WIDTH: int = 1080
    OUTPUT_HEIGHT: int = 1920
    OUTPUT_FPS: int = 30
    OUTPUT_BITRATE: str = "5M"
    
    # Subtitle settings
    SUBTITLE_FONT_SIZE: int = 48
    SUBTITLE_FONT_COLOR: str = "white"
    SUBTITLE_OUTLINE_COLOR: str = "black"
    SUBTITLE_OUTLINE_WIDTH: int = 3
    AVAILABLE_FONTS: List[str] = [
        "Arial",
        "Arial Bold", 
        "Times New Roman",
        "Courier New",
        "Verdana",
        "Georgia",
        "Comic Sans MS",
        "Impact"
    ]
    SUPPORTED_LANGUAGES: List[str] = [
        "en",  # English
        "es",  # Spanish
        "fr",  # French
        "de",  # German
        "it",  # Italian
        "pt",  # Portuguese
        "hi",  # Hindi
        "ja",  # Japanese
        "ko",  # Korean
        "zh",  # Chinese
        "ar",  # Arabic
        "ru",  # Russian
    ]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
