from fastapi import APIRouter
from config import settings

router = APIRouter()


@router.get("/subtitle-options")
async def get_subtitle_options():
    """
    Get available subtitle customization options
    
    Returns available fonts, languages, positions, and styles
    for subtitle customization.
    """
    return {
        "fonts": settings.AVAILABLE_FONTS,
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "es", "name": "Spanish"},
            {"code": "fr", "name": "French"},
            {"code": "de", "name": "German"},
            {"code": "it", "name": "Italian"},
            {"code": "pt", "name": "Portuguese"},
            {"code": "hi", "name": "Hindi"},
            {"code": "ja", "name": "Japanese"},
            {"code": "ko", "name": "Korean"},
            {"code": "zh", "name": "Chinese"},
            {"code": "ar", "name": "Arabic"},
            {"code": "ru", "name": "Russian"},
        ],
        "positions": [
            {"value": "top", "label": "Top"},
            {"value": "center", "label": "Center"},
            {"value": "bottom", "label": "Bottom"},
            {"value": "custom", "label": "Custom"}
        ],
        "styles": [
            {"value": "viral", "label": "Viral (Highlighted words)"},
            {"value": "minimal", "label": "Minimal"},
            {"value": "bold", "label": "Bold"}
        ],
        "font_size_range": {"min": 8, "max": 48, "default": 48},
        "outline_width_range": {"min": 0, "max": 10, "default": 3}
    }
