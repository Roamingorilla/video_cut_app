import yt_dlp
import os
from pathlib import Path
from typing import Optional, Dict
from config import settings
import time


class YouTubeDownloader:
    """Service for downloading YouTube videos with cookie support"""
    
    def __init__(self):
        self.cookies_path = settings.YOUTUBE_COOKIES_PATH
        self.download_dir = settings.TEMP_DIR
        
    def download_video(
        self, 
        url: str, 
        output_path: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, any]:
        """
        Download YouTube video
        
        Args:
            url: YouTube video URL
            output_path: Custom output path (optional)
            progress_callback: Callback function for progress updates
            
        Returns:
            Dictionary with video information and file path
        """
        if output_path is None:
            output_path = os.path.join(self.download_dir, '%(id)s.%(ext)s')
        
        # Configure yt-dlp options
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': output_path,
            'quiet': False,
            'no_warnings': False,
            'extract_flat': False,
            'socket_timeout': 30,
            'retries': 10,
            'fragment_retries': 10,
            'http_chunk_size': 10485760,  # 10MB chunks
            # Add user agent to avoid bot detection
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
        
        # Add cookies if available
        if os.path.exists(self.cookies_path):
            ydl_opts['cookiefile'] = self.cookies_path
            print(f"✅ Using cookies from {self.cookies_path}")
        else:
            print(f"⚠️ No cookies file found at {self.cookies_path}")
            print("   Download may fail for some videos. See README for cookie setup.")
        
        # Add progress hook
        if progress_callback:
            ydl_opts['progress_hooks'] = [self._create_progress_hook(progress_callback)]
        
        # Add extractor args to handle YouTube changes - use iOS client for better success
        ydl_opts['extractor_args'] = {
            'youtube': {
                'player_client': ['ios', 'android', 'web'],
                'player_skip': ['webpage'],
                'skip': ['hls', 'dash'],
            }
        }
        
        # Retry logic with exponential backoff
        max_retries = 3
        retry_delay = 5
        
        for attempt in range(max_retries):
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    print(f"📥 Downloading video from {url} (attempt {attempt + 1}/{max_retries})")
                    
                    # Extract info
                    info = ydl.extract_info(url, download=True)
                    
                    # Get the downloaded file path
                    if 'requested_downloads' in info:
                        file_path = info['requested_downloads'][0]['filepath']
                    else:
                        # Construct file path from template
                        file_path = ydl.prepare_filename(info)
                    
                    return {
                        'success': True,
                        'file_path': file_path,
                        'title': info.get('title', 'Unknown'),
                        'duration': info.get('duration', 0),
                        'thumbnail': info.get('thumbnail'),
                        'description': info.get('description', ''),
                        'uploader': info.get('uploader', 'Unknown'),
                        'view_count': info.get('view_count', 0),
                        'like_count': info.get('like_count', 0),
                    }
                    
            except yt_dlp.utils.DownloadError as e:
                error_msg = str(e)
                
                # Check for specific errors
                if 'Sign in' in error_msg or 'bot' in error_msg.lower():
                    raise Exception(
                        "YouTube bot detection triggered. Please:\n"
                        "1. Export cookies from your browser (see README)\n"
                        "2. Save to backend/youtube_cookies.txt\n"
                        "3. Restart the server"
                    )
                elif 'Video unavailable' in error_msg:
                    raise Exception("Video is unavailable, private, or deleted")
                elif 'age' in error_msg.lower():
                    raise Exception("Video is age-restricted. Cookie authentication required.")
                
                # Retry with exponential backoff
                if attempt < max_retries - 1:
                    print(f"⚠️ Download failed: {error_msg}")
                    print(f"🔄 Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    raise Exception(f"Download failed after {max_retries} attempts: {error_msg}")
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"⚠️ Error: {str(e)}")
                    print(f"🔄 Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    raise Exception(f"Download failed: {str(e)}")
        
        raise Exception("Download failed after all retries")
    
    def _create_progress_hook(self, callback):
        """Create a progress hook for yt-dlp"""
        def hook(d):
            if d['status'] == 'downloading':
                try:
                    percent = d.get('_percent_str', '0%').strip('%')
                    speed = d.get('_speed_str', 'N/A')
                    eta = d.get('_eta_str', 'N/A')
                    
                    callback({
                        'stage': 'downloading',
                        'percent': float(percent) if percent != 'N/A' else 0,
                        'speed': speed,
                        'eta': eta
                    })
                except:
                    pass
            elif d['status'] == 'finished':
                callback({
                    'stage': 'download_complete',
                    'percent': 100
                })
        
        return hook
    
    def get_video_info(self, url: str) -> Dict[str, any]:
        """
        Get video information without downloading
        
        Args:
            url: YouTube video URL
            
        Returns:
            Dictionary with video information
        """
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        if os.path.exists(self.cookies_path):
            ydl_opts['cookiefile'] = self.cookies_path
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                return {
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'thumbnail': info.get('thumbnail'),
                    'description': info.get('description', ''),
                    'uploader': info.get('uploader', 'Unknown'),
                    'view_count': info.get('view_count', 0),
                    'like_count': info.get('like_count', 0),
                }
        except Exception as e:
            raise Exception(f"Failed to get video info: {str(e)}")
