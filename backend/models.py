from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional, Tuple
from datetime import datetime


class SubtitleConfig(BaseModel):
    """Subtitle configuration model with advanced styling options"""
    enabled: bool = Field(default=True, description="Enable or disable subtitles")
    
    # Font settings
    font_size: int = Field(default=48, ge=8, le=120, description="Font size in pixels")
    font_family: str = Field(default="Arial", description="Font family name")
    
    # Position settings
    position: str = Field(default="bottom", description="Subtitle position: top, center, bottom, custom")
    position_y_percent: Optional[float] = Field(default=75.0, ge=0, le=100, description="Y position as percentage of frame height")
    
    # Color settings
    text_color: str = Field(default="white", description="Text color (name, hex, or rgb)")
    outline_color: str = Field(default="black", description="Outline color")
    outline_width: int = Field(default=3, ge=0, le=10, description="Outline width in pixels")
    background_enabled: bool = Field(default=True, description="Enable background highlight for current word")
    background_color: str = Field(default="rgba(255, 215, 0, 200)", description="Background color for highlighted words")
    
    # Language
    language: str = Field(default="en", description="Language code for transcription (ISO 639-1)")
    
    # Style selection - 8 advanced styles
    style: str = Field(
        default="karaoke",
        description="Subtitle style: karaoke, ai_highlight, bold_hook, animated_popup, colored_highlight, minimal_clean, beat_sync, emphasis"
    )
    
    # Animation settings (for animated_popup, beat_sync, emphasis styles)
    animation_type: str = Field(default="pop", description="Animation type: pop, zoom, slide, fade, bounce")
    animation_duration: float = Field(default=0.3, ge=0.1, le=1.0, description="Animation duration in seconds")
    animation_intensity: float = Field(default=1.0, ge=0.5, le=2.0, description="Animation intensity multiplier")
    
    # AI keyword detection settings (for ai_highlight, emphasis styles)
    ai_keyword_detection: bool = Field(default=False, description="Enable AI-powered keyword detection")
    keyword_highlight_color: str = Field(default="yellow", description="Color for AI-detected keywords")
    keyword_sensitivity: float = Field(default=0.7, ge=0.1, le=1.0, description="Keyword detection sensitivity (0.1=many, 1.0=few)")
    
    # Beat sync settings (for beat_sync style)
    beat_sync_enabled: bool = Field(default=False, description="Enable beat synchronization")
    beat_sensitivity: float = Field(default=0.5, ge=0.1, le=1.0, description="Beat detection sensitivity")
    beat_sync_offset: float = Field(default=0.0, ge=-0.5, le=0.5, description="Beat sync timing offset in seconds")
    
    # Emphasis settings (for emphasis style)
    emphasis_scale_factor: float = Field(default=1.5, ge=1.1, le=3.0, description="Scale factor for emphasized words")
    emphasis_color: str = Field(default="gold", description="Color for emphasized words")
    
    # Colored highlight settings (for colored_highlight style)
    highlight_colors: List[str] = Field(
        default=["yellow", "green", "white"],
        description="Colors to cycle through for keyword highlights"
    )
    
    # Bold hook settings (for bold_hook style)
    hook_duration: float = Field(default=5.0, ge=2.0, le=10.0, description="Duration of bold hook at video start (seconds)")
    hook_font_scale: float = Field(default=1.8, ge=1.2, le=3.0, description="Font scale multiplier for hook text")
    
    # Words per line (for minimal_clean and other styles)
    max_words_per_line: int = Field(default=2, ge=1, le=6, description="Maximum words to display per line")
    
    class Config:
        json_schema_extra = {
            "example": {
                "enabled": True,
                "font_size": 48,
                "font_family": "Arial Bold",
                "position": "bottom",
                "position_y_percent": 75.0,
                "text_color": "white",
                "outline_color": "black",
                "outline_width": 3,
                "background_enabled": True,
                "background_color": "rgba(255, 215, 0, 200)",
                "language": "en",
                "style": "karaoke",
                "animation_type": "pop",
                "animation_duration": 0.3,
                "animation_intensity": 1.0,
                "ai_keyword_detection": False,
                "keyword_highlight_color": "yellow",
                "keyword_sensitivity": 0.7,
                "beat_sync_enabled": False,
                "beat_sensitivity": 0.5,
                "beat_sync_offset": 0.0,
                "emphasis_scale_factor": 1.5,
                "emphasis_color": "gold",
                "highlight_colors": ["yellow", "green", "white"],
                "hook_duration": 5.0,
                "hook_font_scale": 1.8,
                "max_words_per_line": 2
            }
        }


class ProcessRequest(BaseModel):
    """Request model for video processing"""
    url: str = Field(..., description="YouTube video URL")
    num_clips: int = Field(default=5, ge=1, le=10, description="Number of clips to generate")
    clip_duration: Tuple[int, int] = Field(default=(20, 60), description="Min and max clip duration in seconds")
    subtitle_config: Optional[SubtitleConfig] = Field(default=None, description="Optional subtitle configuration")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "num_clips": 5,
                "clip_duration": [20, 60],
                "subtitle_config": {
                    "enabled": True,
                    "font_size": 48,
                    "position": "bottom"
                }
            }
        }


class ProcessResponse(BaseModel):
    """Response model for video processing"""
    job_id: str
    status: str
    message: str
    estimated_tokens: int


class JobStatus(BaseModel):
    """Job status model"""
    job_id: str
    status: str  # pending, downloading, analyzing, clipping, rendering, completed, failed
    progress: int  # 0-100
    current_stage: str
    message: str
    clips: List["ClipInfo"] = []
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ClipInfo(BaseModel):
    """Clip information model"""
    clip_id: str
    title: str
    duration: float
    start_time: float
    end_time: float
    score: float
    thumbnail_url: Optional[str] = None
    download_url: str
    file_size: int
    title_suggestions: Optional[List[str]] = None


class TokenBalance(BaseModel):
    """Token balance model"""
    user_id: str
    balance: int
    monthly_free_tokens: int
    subscription_plan: str
    next_refresh: datetime


class TokenTransaction(BaseModel):
    """Token transaction model"""
    transaction_id: str
    user_id: str
    amount: int
    type: str  # debit, credit, refresh
    description: str
    job_id: Optional[str] = None
    timestamp: datetime


class SubscriptionPlan(BaseModel):
    """Subscription plan model"""
    plan_id: str
    name: str
    price: float
    tokens_per_month: int
    features: List[str]


class UserInfo(BaseModel):
    """User information model"""
    user_id: str
    email: str
    display_name: Optional[str] = None
    photo_url: Optional[str] = None
    created_at: datetime
    subscription_plan: str
    token_balance: int


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    message: str
    details: Optional[dict] = None


# Update forward references
JobStatus.model_rebuild()
