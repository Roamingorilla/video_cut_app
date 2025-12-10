from services.youtube_downloader import YouTubeDownloader
from services.transcription_service import TranscriptionService
from services.gemini_service import GeminiService
from services.video_analyzer import VideoAnalyzer
from services.segment_extractor import SegmentExtractor
from services.video_processor import VideoProcessor
from services.subtitle_renderer import SubtitleRenderer
from models import SubtitleConfig
from typing import Dict, Optional, Callable
import os
import uuid
from pathlib import Path
from config import settings
import asyncio
import cv2
import numpy as np

print("🚀 RENDERING SERVICE MODULE LOADED v2.2 - FLUSH VERIFICATION", flush=True)

class RenderingService:
    """Orchestrates the complete video processing pipeline"""

    def __init__(self):
        self.downloader = YouTubeDownloader()
        self.transcriber = TranscriptionService()
        self.analyzer = VideoAnalyzer()
        self.gemini = GeminiService()
        self.extractor = SegmentExtractor()
        self.processor = VideoProcessor()

    async def process_video(
        self,
        url: str,
        num_clips: int = 5,
        clip_duration_range: tuple = (20, 60),
        progress_callback: Optional[Callable] = None,
        subtitle_config: Optional[SubtitleConfig] = None
    ) -> Dict:

        job_id = str(uuid.uuid4())

        try:
            # 1. Download
            await self._update_progress(progress_callback, {
                "stage": "downloading",
                "percent": 0,
                "message": "Downloading video..."
            })

            download_result = self.downloader.download_video(
                url,
                progress_callback=lambda p: self._sync_progress_callback(progress_callback, p)
            )

            video_path = download_result["file_path"]
            video_title = download_result["title"]
            video_duration = download_result["duration"]

            # 2. Transcribe
            await self._update_progress(progress_callback, {
                "stage": "transcribing",
                "percent": 20,
                "message": "Transcribing audio..."
            })

            # Get language from subtitle config
            language = subtitle_config.language if subtitle_config else "en"
            transcription = self.transcriber.transcribe(
                video_path,
                language=language,
                progress_callback=lambda p: self._sync_progress_callback(progress_callback, p)
            )
            
            # Check if video has minimal speech (music-only, instrumental)
            is_music_only = transcription.get('low_speech', False)
            if is_music_only:
                print("🎵 Music-only video detected - using visual-based segmentation")

            # 3. Analyze video
            await self._update_progress(progress_callback, {
                "stage": "analyzing",
                "percent": 40,
                "message": "Analyzing video..."
            })

            video_analysis = self.analyzer.analyze_video(video_path)

            # 4. AI analysis with EXACT TIMESTAMPS (skip for music-only videos)
            if not is_music_only:
                await self._update_progress(progress_callback, {
                    "stage": "ai_analysis",
                    "percent": 55,
                    "message": "AI analyzing transcript for best moments..."
                })

                try:
                    # NEW: Use Gemini to get exact timestamps
                    print(f"🤖 Calling Gemini with {len(transcription.get('segments', []))} transcript segments...")
                    ai_analysis = self.gemini.analyze_transcript_with_timestamps(
                        transcription,  # Pass full transcript data with timestamps
                        video_duration,
                        num_clips=num_clips,
                        clip_duration_range=clip_duration_range
                    )
                    
                    # Extract segments directly from Gemini's response
                    segments = ai_analysis.get('segments', [])
                    print(f"🎯 Gemini returned {len(segments)} segments with exact timestamps")
                    
                    if not segments:
                        print("⚠️ WARNING: Gemini returned 0 segments! Using fallback...")
                        from services.gemini_service import GeminiService
                        gemini_temp = GeminiService()
                        ai_analysis = gemini_temp._get_default_analysis_with_timestamps(
                            video_duration, num_clips, clip_duration_range
                        )
                        segments = ai_analysis.get('segments', [])
                        print(f"📦 Fallback generated {len(segments)} segments")
                        
                except Exception as e:
                    print(f"❌ ERROR in Gemini analysis: {e}")
                    import traceback
                    traceback.print_exc()
                    
                    # Use fallback segments
                    print("🔄 Using fallback segments due to error...")
                    from services.gemini_service import GeminiService
                    gemini_temp = GeminiService()
                    ai_analysis = gemini_temp._get_default_analysis_with_timestamps(
                        video_duration, num_clips, clip_duration_range
                    )
                    segments = ai_analysis.get('segments', [])
                
            else:
                # For music-only videos, use fallback segments
                await self._update_progress(progress_callback, {
                    "stage": "ai_analysis",
                    "percent": 55,
                    "message": "Analyzing visual content..."
                })
                
                # Generate fallback segments for music videos
                from services.gemini_service import GeminiService
                gemini_temp = GeminiService()
                ai_analysis = gemini_temp._get_default_analysis_with_timestamps(
                    video_duration, num_clips, clip_duration_range
                )
                segments = ai_analysis.get('segments', [])

            # 6. Render clips
            clips = []
            for i, segment in enumerate(segments):
                try:
                    # Map Gemini's field names to expected format
                    segment_data = {
                        'start': segment.get('start_time', 0),
                        'end': segment.get('end_time', 30),
                        'title': segment.get('title', f'Clip {i+1}'),
                        'description': segment.get('description', ''),
                        'hashtags': segment.get('hashtags', []),
                        'score': segment.get('score', 50)
                    }
                    
                    print(f"🎬 Rendering clip {i+1}/{len(segments)}: {segment_data['start']:.1f}s - {segment_data['end']:.1f}s")
                    print(f"   Title: {segment_data['title']}")
                    
                    clip_info = await self._render_clip(
                        video_path,
                        segment_data,
                        transcription,
                        video_analysis,
                        job_id,
                        i,
                        is_music_only,
                        subtitle_config
                    )
                    
                    # Add Gemini metadata to clip info
                    clip_info['title'] = segment_data['title']
                    clip_info['title_suggestions'] = [segment_data['title']]
                    
                    clips.append(clip_info)
                    print(f"✅ Clip {i+1} rendered successfully")
                except Exception as e:
                    print(f"❌ ERROR rendering clip {i+1}:")
                    print(f"   Error type: {type(e).__name__}")
                    print(f"   Error message: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    # Continue with next clip instead of failing completely
                    continue

            # 7. Completed
            await self._update_progress(progress_callback, {
                "stage": "completed",
                "percent": 100,
                "message": f"Generated {len(clips)} clips"
            })

            return {
                "job_id": job_id,
                "status": "completed",
                "video_title": video_title,
                "clips": clips
            }

        except Exception as e:
            return {
                "job_id": job_id,
                "status": "failed",
                "error": str(e)
            }

    async def process_video_from_file(
        self,
        file_path: str,
        num_clips: int = 5,
        clip_duration_range: tuple = (20, 60),
        progress_callback: Optional[Callable] = None,
        subtitle_config: Optional[SubtitleConfig] = None
    ) -> Dict:
        """Process uploaded video file (skips download step)"""
        
        job_id = str(uuid.uuid4())
        
        try:
            # Get video metadata
            import subprocess
            import json
            
            cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', file_path]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            metadata = json.loads(result.stdout)
            
            video_title = Path(file_path).stem
            video_duration = float(metadata.get('format', {}).get('duration', 0))
            video_path = file_path
            
            # 1. Transcribe
            await self._update_progress(progress_callback, {
                "stage": "transcribing",
                "percent": 10,
                "message": "Transcribing audio..."
            })
            
            # Get language from subtitle config
            language = subtitle_config.language if subtitle_config else "en"
            transcription = self.transcriber.transcribe(
                video_path,
                language=language,
                progress_callback=lambda p: self._sync_progress_callback(progress_callback, p)
            )
            
            # Check if video has minimal speech (music-only, instrumental)
            is_music_only = transcription.get('low_speech', False)
            if is_music_only:
                print("🎵 Music-only video detected - using visual-based segmentation")
            
            # 2. Analyze video
            await self._update_progress(progress_callback, {
                "stage": "analyzing",
                "percent": 35,
                "message": "Analyzing video..."
            })

            print(f"🔍 Analyzing video content for visual cues...", flush=True)
            video_analysis = self.analyzer.analyze_video(video_path)
            print(f"✅ Video analysis complete. Face detections: {len(video_analysis.get('face_detections', []))}", flush=True)
            
            # 3. AI analysis with EXACT TIMESTAMPS (skip for music-only videos)
            print(f"🎵 is_music_only status: {is_music_only}", flush=True)
            
            if not is_music_only:
                await self._update_progress(progress_callback, {
                    "stage": "ai_analysis",
                    "percent": 50,
                    "message": "AI analyzing transcript for best moments..."
                })

                try:
                    # NEW: Use Gemini to get exact timestamps
                    print(f"🤖 Calling Gemini with {len(transcription.get('segments', []))} transcript segments...")
                    ai_analysis = self.gemini.analyze_transcript_with_timestamps(
                        transcription,  # Pass full transcript data with timestamps
                        video_duration,
                        num_clips=num_clips,
                        clip_duration_range=clip_duration_range
                    )
                    
                    # Extract segments directly from Gemini's response
                    segments = ai_analysis.get('segments', [])
                    print(f"🎯 Gemini returned {len(segments)} segments with exact timestamps")
                    
                    if not segments:
                        print("⚠️ WARNING: Gemini returned 0 segments! Using fallback...")
                        from services.gemini_service import GeminiService
                        gemini_temp = GeminiService()
                        ai_analysis = gemini_temp._get_default_analysis_with_timestamps(
                            video_duration, num_clips, clip_duration_range
                        )
                        segments = ai_analysis.get('segments', [])
                        print(f"📦 Fallback generated {len(segments)} segments")
                        
                except Exception as e:
                    print(f"❌ ERROR in Gemini analysis: {e}")
                    import traceback
                    traceback.print_exc()
                    
                    # Use fallback segments
                    print("🔄 Using fallback segments due to error...")
                    from services.gemini_service import GeminiService
                    gemini_temp = GeminiService()
                    ai_analysis = gemini_temp._get_default_analysis_with_timestamps(
                        video_duration, num_clips, clip_duration_range
                    )
                    segments = ai_analysis.get('segments', [])
                
            else:
                # For music-only videos, use fallback segments
                await self._update_progress(progress_callback, {
                    "stage": "ai_analysis",
                    "percent": 50,
                    "message": "Analyzing visual content..."
                })
                
                 # Generate fallback segments for music videos
                from services.gemini_service import GeminiService
                gemini_temp = GeminiService()
                ai_analysis = gemini_temp._get_default_analysis_with_timestamps(
                    video_duration, num_clips, clip_duration_range
                )
                segments = ai_analysis.get('segments', [])
            
            # 4. Cleanup/Next steps (Segments are now ready)
            await self._update_progress(progress_callback, {
                "stage": "extracting_segments",
                "percent": 60,
                "message": "Preparing segments..."
            })
            
            # 5. Render clips
            clips = []
            for i, segment in enumerate(segments):
                try:
                    # Map Gemini's field names to expected format
                    segment_data = {
                        'start': segment.get('start_time', 0),
                        'end': segment.get('end_time', 30),
                        'title': segment.get('title', f'Clip {i+1}'),
                        'description': segment.get('description', ''),
                        'hashtags': segment.get('hashtags', []),
                        'score': segment.get('score', 50)
                    }
                    
                    print(f"🎬 Rendering clip {i+1}/{len(segments)}: {segment_data['start']:.1f}s - {segment_data['end']:.1f}s")
                    print(f"   Title: {segment_data['title']}")

                    clip_info = await self._render_clip(
                        video_path,
                        segment_data,
                        transcription,
                        video_analysis,
                        job_id,
                        i,
                        is_music_only,
                        subtitle_config
                    )
                    
                    # Add Gemini metadata to clip info
                    clip_info['title'] = segment_data['title']
                    clip_info['title_suggestions'] = [segment_data['title']]
                    
                    clips.append(clip_info)
                    print(f"✅ Clip {i+1} rendered successfully")
                except Exception as e:
                    print(f"❌ ERROR rendering clip {i+1}:")
                    print(f"   Error type: {type(e).__name__}")
                    print(f"   Error message: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    # Continue with next clip instead of failing completely
                    continue
            
            # 6. Completed
            await self._update_progress(progress_callback, {
                "stage": "completed",
                "percent": 100,
                "message": f"Generated {len(clips)} clips"
            })
            
            return {
                "job_id": job_id,
                "status": "completed",
                "video_title": video_title,
                "clips": clips
            }
            
        except Exception as e:
            print(f"❌ CRITICAL ERROR in process_video_from_file: {str(e)}", flush=True)
            import traceback
            traceback.print_exc()
            return {
                "job_id": job_id,
                "status": "failed",
                "error": str(e)
            }

    async def _render_clip(
        self,
        video_path: str,
        segment: dict,
        transcription: dict,
        video_analysis: dict,
        job_id: str,
        clip_index: int,
        is_music_only: bool = False,
        subtitle_config: Optional[SubtitleConfig] = None
    ) -> Dict:
        """Render a single clip with subtitles"""

        output_dir = Path(settings.DOWNLOAD_DIR) / job_id
        output_dir.mkdir(parents=True, exist_ok=True)

        processed_path = output_dir / f"clip_{clip_index}_processed.mp4"

        self.processor.process_clip(
            video_path,
            str(processed_path),
            segment["start"],
            segment["end"],
            video_analysis.get("face_detections", [])
        )

        final_path = output_dir / f"clip_{clip_index}_final.mp4"

        # Create subtitle renderer with configuration
        subtitle_renderer = SubtitleRenderer(config=subtitle_config)

        # Determine if we should add subtitles
        should_add_subtitles = not is_music_only
        if subtitle_config is not None:
            should_add_subtitles = should_add_subtitles and subtitle_config.enabled
        
        if should_add_subtitles:
            try:
                # Get words for this segment (absolute timestamps)
                words = self.transcriber.get_words_at_time(
                    transcription,
                    segment["start"],
                    segment["end"]
                )
                
                # Normalize word timestamps to be relative to the clip start (0.0s)
                normalized_words = []
                for w in words:
                    nw = w.copy()
                    nw['start'] = max(0.0, nw['start'] - segment['start'])
                    nw['end'] = max(0.0, nw['end'] - segment['start'])
                    normalized_words.append(nw)
                
                print(f"✅ Normalized {len(normalized_words)} words for subtitle rendering", flush=True)

                subtitle_renderer.create_subtitle_video(
                    str(processed_path),
                    str(final_path),
                    normalized_words,
                    subtitle_config.style if subtitle_config else "viral"
                )
            except Exception as e:
                print(f"❌ Error adding subtitles to clip {clip_index}: {e}", flush=True)
                import traceback
                traceback.print_exc()
                # If subtitle rendering fails, just copy the processed video
                import shutil
                shutil.copy(str(processed_path), str(final_path))
        else:
            # For music-only videos or disabled subtitles, just use the processed video
            import shutil
            shutil.copy(str(processed_path), str(final_path))

        thumbnail_path = output_dir / f"clip_{clip_index}_thumb.jpg"
        self.processor.extract_thumbnail(
            str(final_path),
            str(thumbnail_path),
            timestamp=1.0
        )

        file_size = os.path.getsize(final_path)

        segment_text = self.transcriber.get_transcript_at_time(
            transcription,
            segment["start"],
            segment["end"]
        )

        # Get titles from AI analysis if available, otherwise use defaults
        # PRIORITIZE the title directly from the segment data (which comes from Gemini)
        title = segment.get("title", f"Clip {clip_index + 1}")
        
        # Get title suggestions if available, otherwise just use the main title
        if "title_suggestions" in segment:
            titles = segment["title_suggestions"]
        else:
            # Check transcription AI analysis as backup
            ai_analysis = transcription.get('ai_analysis', {})
            segment_titles = ai_analysis.get('segment_titles', [])
            
            if segment_titles and clip_index < len(segment_titles):
                titles = segment_titles
            else:
                titles = [title]

        return {
            "clip_id": f"{job_id}_{clip_index}",
            "title": title,
            "title_suggestions": titles[:3],  # Return top 3 suggestions
            "duration": segment["end"] - segment["start"],
            "start_time": segment["start"],
            "end_time": segment["end"],
            "score": segment["score"],
            "file_path": str(final_path),
            "thumbnail_path": str(thumbnail_path),
            "download_url": f"/api/download/{job_id}/{clip_index}",
            "file_size": file_size
        }

    async def _update_progress(self, callback: Optional[Callable], data: Dict):
        if callback:
            await callback(data)

    def _sync_progress_callback(self, async_callback: Optional[Callable], data: Dict):
        if not async_callback:
            return
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(async_callback(data))
            else:
                loop.run_until_complete(async_callback(data))
        except Exception:
            pass
