from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from auth_middleware import get_current_user
from pathlib import Path
from config import settings
import os
import zipfile
import io

router = APIRouter()


@router.get("/{job_id}/{clip_index}")
async def download_clip(
    job_id: str,
    clip_index: int,
    user: dict = Depends(get_current_user)
):
    """
    Download a specific clip
    """
    # Verify job belongs to user
    from firebase_config import get_firestore_client
    db = get_firestore_client()
    
    job_doc = db.collection('jobs').document(job_id).get()
    
    if not job_doc.exists:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_data = job_doc.to_dict()
    
    if job_data['user_id'] != user['uid']:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get clip file path
    clip_path = Path(settings.DOWNLOAD_DIR) / job_id / f"clip_{clip_index}_final.mp4"
    
    if not clip_path.exists():
        raise HTTPException(status_code=404, detail="Clip file not found")
    
    return FileResponse(
        path=str(clip_path),
        media_type='video/mp4',
        filename=f"short_{clip_index + 1}.mp4"
    )


@router.get("/zip/{job_id}")
async def download_all_clips(
    job_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Download all clips as a zip file
    """
    # Verify job belongs to user
    from firebase_config import get_firestore_client
    db = get_firestore_client()
    
    job_doc = db.collection('jobs').document(job_id).get()
    
    if not job_doc.exists:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_data = job_doc.to_dict()
    
    if job_data['user_id'] != user['uid']:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Create zip file in memory
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        job_dir = Path(settings.DOWNLOAD_DIR) / job_id
        
        if not job_dir.exists():
            raise HTTPException(status_code=404, detail="Job files not found")
        
        # Add all final clips to zip
        for clip_file in job_dir.glob("clip_*_final.mp4"):
            clip_index = int(clip_file.stem.split('_')[1])
            zip_file.write(
                clip_file,
                arcname=f"short_{clip_index + 1}.mp4"
            )
    
    zip_buffer.seek(0)
    
    return StreamingResponse(
        zip_buffer,
        media_type='application/zip',
        headers={
            'Content-Disposition': f'attachment; filename="youtube_shorts_{job_id}.zip"'
        }
    )


@router.get("/thumbnail/{job_id}/{clip_index}")
async def get_thumbnail(
    job_id: str,
    clip_index: int
):
    """
    Get thumbnail for a clip (public access for preview)
    """
    thumbnail_path = Path(settings.DOWNLOAD_DIR) / job_id / f"clip_{clip_index}_thumb.jpg"
    
    if not thumbnail_path.exists():
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    
    return FileResponse(
        path=str(thumbnail_path),
        media_type='image/jpeg'
    )
