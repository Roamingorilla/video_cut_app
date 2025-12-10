import ffmpeg
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from config import settings
import os


class VideoProcessor:
    """Service for processing videos with FFmpeg"""
    
    def __init__(self):
        self.output_width = settings.OUTPUT_WIDTH
        self.output_height = settings.OUTPUT_HEIGHT
        self.output_fps = settings.OUTPUT_FPS
        self.output_bitrate = settings.OUTPUT_BITRATE
    
    def process_clip(
        self,
        input_path: str,
        output_path: str,
        start_time: float,
        end_time: float,
        face_detections: List[Dict] = None,
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        Process a video clip: extract, convert to 9:16, smart crop
        
        Args:
            input_path: Path to input video
            output_path: Path for output video
            start_time: Start time in seconds
            end_time: End time in seconds
            face_detections: Face detection data for smart cropping
            progress_callback: Callback for progress updates
            
        Returns:
            Path to processed video
        """
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Input video not found: {input_path}")
        
        duration = end_time - start_time
        
        print(f"🎬 Processing clip: {start_time:.1f}s - {end_time:.1f}s")
        
        if progress_callback:
            progress_callback({
                'stage': 'processing_clip',
                'percent': 10,
                'message': 'Extracting clip...'
            })
        
        # Get input video info
        probe = ffmpeg.probe(input_path)
        video_info = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        input_width = int(video_info['width'])
        input_height = int(video_info['height'])
        
        # Decide strategy: Crop (Portrait) or Blur Background (Landscape)
        aspect_ratio = input_width / input_height
        is_landscape = aspect_ratio > 1.2
        
        try:
            if is_landscape:
                print("🌄 Landscape video detected: Using Blur Background strategy")
                return self._process_clip_blur_background(
                    input_path, output_path, start_time, duration, 
                    input_width, input_height
                )
            else:
                # Use standard crop for square/portrait
                return self._process_clip_crop(
                    input_path, output_path, start_time, duration,
                    input_width, input_height, face_detections
                )
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise Exception(f"FFmpeg processing failed: {error_msg}")

    def _process_clip_crop(
        self,
        input_path: str,
        output_path: str,
        start_time: float,
        duration: float,
        input_width: int,
        input_height: int,
        face_detections: List[Dict]
    ) -> str:
        """Standard center/face crop logic"""
        
        # Determine crop region
        crop_params = self._calculate_crop_region(
            input_width,
            input_height,
            start_time,
            start_time + duration,
            face_detections
        )
        
        # Build FFmpeg command
        input_stream = ffmpeg.input(input_path, ss=start_time, t=duration)
        video = input_stream.video
        video = ffmpeg.filter(
            video, 'crop', 
            crop_params['width'], crop_params['height'], 
            crop_params['x'], crop_params['y']
        )
        video = ffmpeg.filter(video, 'scale', self.output_width, self.output_height)
        video = ffmpeg.filter(video, 'fps', fps=self.output_fps)
        audio = input_stream.audio.filter('loudnorm')
        
        self._run_ffmpeg(video, audio, output_path)
        return output_path

    def _process_clip_blur_background(
        self,
        input_path: str,
        output_path: str,
        start_time: float,
        duration: float,
        input_width: int,
        input_height: int
    ) -> str:
        """Fit video width and add blurred background"""
        
        # Input streams (read twice to keep graph simple)
        inp_bg = ffmpeg.input(input_path, ss=start_time, t=duration)
        inp_fg = ffmpeg.input(input_path, ss=start_time, t=duration)
        
        # Background: Scale to fill height, crop center, blur
        # Calculate scale to fill height
        scale_factor = self.output_height / input_height
        bg_width = int(input_width * scale_factor)
        
        bg = (
            inp_bg.video
            .filter('scale', bg_width, self.output_height)
            .filter('crop', self.output_width, self.output_height)
            .filter('boxblur', 20)
            .filter('setsar', 1)
        )
        
        # Foreground: Scale to fit width, maintain aspect
        fg = (
            inp_fg.video
            .filter('scale', self.output_width, -1)
            .filter('setsar', 1)
        )
        
        # Overlay
        video = ffmpeg.overlay(bg, fg, x=0, y='(main_h-overlay_h)/2')
        video = ffmpeg.filter(video, 'fps', fps=self.output_fps)
        
        # Audio
        audio = inp_fg.audio.filter('loudnorm')
        
        self._run_ffmpeg(video, audio, output_path)
        return output_path

    def _run_ffmpeg(self, video_stream, audio_stream, output_path):
        """Helper to run ffmpeg render"""
        output = ffmpeg.output(
            video_stream,
            audio_stream,
            output_path,
            vcodec='libx264',
            acodec='aac',
            video_bitrate=self.output_bitrate,
            audio_bitrate='192k',
            preset='medium',
            pix_fmt='yuv420p',
            movflags='faststart'
        )
        try:
            cmd = ffmpeg.compile(output, overwrite_output=True)
            print(f"🎬 Running FFmpeg: {' '.join(cmd)}")
        except:
            pass
            
        ffmpeg.run(output, overwrite_output=True, quiet=False)
        print(f"✅ Clip processed: {output_path}")
    
    def _calculate_crop_region(
        self,
        input_width: int,
        input_height: int,
        start_time: float,
        end_time: float,
        face_detections: List[Dict] = None
    ) -> Dict[str, int]:
        """
        Calculate optimal crop region for 9:16 aspect ratio
        
        Args:
            input_width: Input video width
            input_height: Input video height
            start_time: Clip start time
            end_time: Clip end time
            face_detections: Face detection data
            
        Returns:
            Dictionary with crop parameters (x, y, width, height)
        """
        # Target aspect ratio (9:16)
        target_aspect = 9 / 16
        
        # Calculate crop dimensions
        if input_width / input_height > target_aspect:
            # Video is wider than 9:16, crop width
            crop_height = input_height
            crop_width = int(crop_height * target_aspect)
        else:
            # Video is taller than 9:16, crop height
            crop_width = input_width
            crop_height = int(crop_width / target_aspect)
        
        # Determine crop position
        if face_detections:
            # Smart crop: center on faces
            relevant_faces = [
                f for f in face_detections
                if start_time <= f['time'] <= end_time
            ]
            
            if relevant_faces:
                # Calculate average face position
                avg_x = np.mean([f['center_x'] for f in relevant_faces])
                avg_y = np.mean([f['center_y'] for f in relevant_faces])
                
                # Center crop on average face position
                crop_x = int(avg_x - crop_width / 2)
                crop_y = int(avg_y - crop_height / 2)
                
                # Ensure crop is within bounds
                crop_x = max(0, min(crop_x, input_width - crop_width))
                crop_y = max(0, min(crop_y, input_height - crop_height))
                
                return {
                    'x': crop_x,
                    'y': crop_y,
                    'width': crop_width,
                    'height': crop_height
                }
        
        # Default: center crop
        crop_x = (input_width - crop_width) // 2
        crop_y = (input_height - crop_height) // 2
        
        return {
            'x': crop_x,
            'y': crop_y,
            'width': crop_width,
            'height': crop_height
        }
    
    def add_zoom_effect(
        self,
        input_path: str,
        output_path: str,
        zoom_factor: float = 1.1,
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        Add dynamic zoom effect to video
        
        Args:
            input_path: Path to input video
            output_path: Path for output video
            zoom_factor: Zoom factor (1.0 = no zoom, 1.2 = 20% zoom)
            progress_callback: Callback for progress updates
            
        Returns:
            Path to processed video
        """
        try:
            # Apply zoom with smooth transition
            stream = ffmpeg.input(input_path)
            
            # Zoompan filter for dynamic zoom
            stream = ffmpeg.filter(
                stream,
                'zoompan',
                z=f'min(zoom+0.0015,{zoom_factor})',
                d=1,
                s=f'{self.output_width}x{self.output_height}'
            )
            
            output = ffmpeg.output(
                stream,
                output_path,
                vcodec='libx264',
                preset='medium',
                pix_fmt='yuv420p'
            )
            
            ffmpeg.run(output, overwrite_output=True, quiet=True)
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise Exception(f"Zoom effect failed: {error_msg}")
    
    def extract_thumbnail(
        self,
        video_path: str,
        output_path: str,
        timestamp: float = 0
    ) -> str:
        """
        Extract a thumbnail from video
        
        Args:
            video_path: Path to video file
            output_path: Path for thumbnail image
            timestamp: Time in seconds to extract thumbnail
            
        Returns:
            Path to thumbnail image
        """
        try:
            stream = ffmpeg.input(video_path, ss=timestamp)
            stream = ffmpeg.filter(stream, 'scale', 480, -1)
            stream = ffmpeg.output(stream, output_path, vframes=1)
            
            ffmpeg.run(stream, overwrite_output=True, quiet=True)
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise Exception(f"Thumbnail extraction failed: {error_msg}")
    
    def get_video_duration(self, video_path: str) -> float:
        """Get video duration in seconds"""
        probe = ffmpeg.probe(video_path)
        return float(probe['format']['duration'])
    
    def get_video_info(self, video_path: str) -> Dict:
        """Get comprehensive video information"""
        probe = ffmpeg.probe(video_path)
        video_info = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        audio_info = next((s for s in probe['streams'] if s['codec_type'] == 'audio'), None)
        
        return {
            'duration': float(probe['format']['duration']),
            'width': int(video_info['width']),
            'height': int(video_info['height']),
            'fps': eval(video_info['r_frame_rate']),
            'codec': video_info['codec_name'],
            'bitrate': int(probe['format'].get('bit_rate', 0)),
            'has_audio': audio_info is not None
        }
