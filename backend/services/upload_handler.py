import os
import shutil
from pathlib import Path
from typing import Dict, Optional
from fastapi import UploadFile, HTTPException
import subprocess
import json
from config import settings


class UploadHandler:
    """Service for handling video file uploads"""
    
    def __init__(self):
        self.upload_dir = settings.UPLOAD_DIR
        self.max_size_mb = int(os.getenv('MAX_UPLOAD_SIZE_MB', '500'))
        self.allowed_formats = os.getenv(
            'ALLOWED_VIDEO_FORMATS', 
            'mp4,mov,avi,mkv,webm,flv'
        ).split(',')
        
        # Ensure upload directory exists
        os.makedirs(self.upload_dir, exist_ok=True)
    
    async def save_uploaded_file(
        self, 
        file: UploadFile,
        user_id: str
    ) -> Dict[str, any]:
        """
        Save uploaded video file and extract metadata
        
        Args:
            file: Uploaded file from FastAPI
            user_id: User ID for organizing uploads
            
        Returns:
            Dictionary with file path and metadata
            
        Raises:
            HTTPException: If file validation fails
        """
        # Validate file extension
        file_ext = Path(file.filename).suffix.lower().replace('.', '')
        if file_ext not in self.allowed_formats:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file format. Allowed: {', '.join(self.allowed_formats)}"
            )
        
        # Generate unique filename
        import uuid
        unique_id = str(uuid.uuid4())
        filename = f"{user_id}_{unique_id}.{file_ext}"
        file_path = os.path.join(self.upload_dir, filename)
        
        # Save file with size validation
        try:
            file_size = 0
            max_size_bytes = self.max_size_mb * 1024 * 1024
            
            with open(file_path, 'wb') as f:
                while chunk := await file.read(8192):  # 8KB chunks
                    file_size += len(chunk)
                    
                    # Check size limit
                    if file_size > max_size_bytes:
                        f.close()
                        os.remove(file_path)
                        raise HTTPException(
                            status_code=413,
                            detail=f"File too large. Max size: {self.max_size_mb}MB"
                        )
                    
                    f.write(chunk)
            
            print(f"✅ Uploaded file saved: {filename} ({file_size / 1024 / 1024:.2f}MB)")
            
            # Extract video metadata
            metadata = self._extract_metadata(file_path)
            
            return {
                'success': True,
                'file_path': file_path,
                'filename': filename,
                'file_size': file_size,
                'original_filename': file.filename,
                **metadata
            }
            
        except HTTPException:
            raise
        except Exception as e:
            # Clean up on error
            if os.path.exists(file_path):
                os.remove(file_path)
            raise HTTPException(
                status_code=500,
                detail=f"Failed to save file: {str(e)}"
            )
    
    def _extract_metadata(self, file_path: str) -> Dict[str, any]:
        """Extract video metadata using FFprobe"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                file_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                print(f"⚠️ FFprobe failed: {result.stderr}")
                return {
                    'duration': 0,
                    'width': 0,
                    'height': 0,
                    'fps': 0
                }
            
            data = json.loads(result.stdout)
            
            # Extract video stream info
            video_stream = next(
                (s for s in data.get('streams', []) if s.get('codec_type') == 'video'),
                {}
            )
            
            duration = float(data.get('format', {}).get('duration', 0))
            width = video_stream.get('width', 0)
            height = video_stream.get('height', 0)
            
            # Calculate FPS
            fps_str = video_stream.get('r_frame_rate', '0/1')
            try:
                num, den = map(int, fps_str.split('/'))
                fps = num / den if den != 0 else 0
            except:
                fps = 0
            
            print(f"📊 Video metadata: {duration:.1f}s, {width}x{height}, {fps:.1f}fps")
            
            return {
                'duration': duration,
                'width': width,
                'height': height,
                'fps': fps,
                'title': Path(file_path).stem
            }
            
        except Exception as e:
            print(f"⚠️ Failed to extract metadata: {str(e)}")
            return {
                'duration': 0,
                'width': 0,
                'height': 0,
                'fps': 0
            }
    
    def cleanup_file(self, file_path: str):
        """Delete uploaded file"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"🗑️ Cleaned up uploaded file: {file_path}")
        except Exception as e:
            print(f"⚠️ Failed to cleanup file: {str(e)}")
