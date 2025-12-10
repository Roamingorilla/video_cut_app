import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
import librosa
import soundfile as sf
from scipy import signal
from config import settings
import os


class VideoAnalyzer:
    """Service for analyzing video content to identify engaging segments"""
    
    def __init__(self):
        self.face_cascade = None
        
    def _load_face_detector(self):
        """Lazy load face detection model"""
        if self.face_cascade is None:
            # Load OpenCV's pre-trained face detector
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
    
    def analyze_video(
        self,
        video_path: str,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, any]:
        """
        Comprehensive video analysis
        
        Args:
            video_path: Path to video file
            progress_callback: Callback for progress updates
            
        Returns:
            Analysis results including audio energy, scene changes, and face positions
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        print(f"🔍 Analyzing video: {video_path}")
        
        results = {
            'audio_analysis': {},
            'scene_changes': [],
            'face_detections': [],
            'video_info': {}
        }
        
        # Get video info
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = frame_count / fps if fps > 0 else 0
        
        results['video_info'] = {
            'fps': fps,
            'frame_count': frame_count,
            'width': width,
            'height': height,
            'duration': duration
        }
        
        cap.release()
        
        # Analyze audio
        if progress_callback:
            progress_callback({
                'stage': 'analyzing_audio',
                'percent': 10,
                'message': 'Analyzing audio energy...'
            })
        
        results['audio_analysis'] = self.analyze_audio(video_path)
        
        # Detect scene changes
        if progress_callback:
            progress_callback({
                'stage': 'detecting_scenes',
                'percent': 40,
                'message': 'Detecting scene changes...'
            })
        
        results['scene_changes'] = self.detect_scene_changes(
            video_path,
            progress_callback=lambda p: progress_callback({
                'stage': 'detecting_scenes',
                'percent': 40 + int(p * 0.3),
                'message': f'Detecting scene changes... {int(p)}%'
            }) if progress_callback else None
        )
        
        # Detect faces
        if progress_callback:
            progress_callback({
                'stage': 'detecting_faces',
                'percent': 70,
                'message': 'Detecting faces...'
            })
        
        results['face_detections'] = self.detect_faces(
            video_path,
            progress_callback=lambda p: progress_callback({
                'stage': 'detecting_faces',
                'percent': 70 + int(p * 0.3),
                'message': f'Detecting faces... {int(p)}%'
            }) if progress_callback else None
        )
        
        if progress_callback:
            progress_callback({
                'stage': 'analysis_complete',
                'percent': 100,
                'message': 'Video analysis complete'
            })
        
        print(f"✅ Video analysis complete")
        
        return results
    
    def analyze_audio(self, video_path: str) -> Dict[str, any]:
        """
        Analyze audio for speech energy and engagement
        
        Args:
            video_path: Path to video file
            
        Returns:
            Audio analysis results
        """
        try:
            # Load audio
            y, sr = librosa.load(video_path, sr=None, mono=True)
            
            # Calculate RMS energy
            rms = librosa.feature.rms(y=y)[0]
            
            # Calculate frame times
            hop_length = 512
            frame_times = librosa.frames_to_time(
                np.arange(len(rms)),
                sr=sr,
                hop_length=hop_length
            )
            
            # Detect speech segments (high energy periods)
            threshold = np.percentile(rms, 30)  # 30th percentile as threshold
            speech_frames = rms > threshold
            
            # Find continuous speech segments
            speech_segments = []
            in_speech = False
            start_time = 0
            
            for i, is_speech in enumerate(speech_frames):
                if is_speech and not in_speech:
                    start_time = frame_times[i]
                    in_speech = True
                elif not is_speech and in_speech:
                    end_time = frame_times[i]
                    if end_time - start_time > 1.0:  # Minimum 1 second
                        speech_segments.append({
                            'start': start_time,
                            'end': end_time,
                            'duration': end_time - start_time
                        })
                    in_speech = False
            
            # Calculate energy peaks (exciting moments)
            energy_peaks = []
            peak_threshold = np.percentile(rms, 80)  # Top 20% energy
            
            for i, energy in enumerate(rms):
                if energy > peak_threshold:
                    energy_peaks.append({
                        'time': frame_times[i],
                        'energy': float(energy)
                    })
            
            return {
                'duration': len(y) / sr,
                'sample_rate': sr,
                'rms_energy': rms.tolist(),
                'frame_times': frame_times.tolist(),
                'speech_segments': speech_segments,
                'energy_peaks': energy_peaks,
                'avg_energy': float(np.mean(rms)),
                'max_energy': float(np.max(rms))
            }
            
        except Exception as e:
            print(f"⚠️ Audio analysis failed: {str(e)}")
            return {
                'error': str(e),
                'speech_segments': [],
                'energy_peaks': []
            }
    
    def detect_scene_changes(
        self,
        video_path: str,
        threshold: float = 30.0,
        progress_callback: Optional[callable] = None
    ) -> List[Dict]:
        """
        Detect scene changes in video
        
        Args:
            video_path: Path to video file
            threshold: Threshold for scene change detection
            progress_callback: Callback for progress updates
            
        Returns:
            List of scene change timestamps
        """
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        scene_changes = []
        prev_frame = None
        frame_idx = 0
        
        # Sample every Nth frame for performance
        sample_rate = max(1, int(fps / 2))  # Sample 2 times per second
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_idx % sample_rate == 0:
                # Convert to grayscale and resize for faster processing
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray = cv2.resize(gray, (320, 180))
                
                if prev_frame is not None:
                    # Calculate frame difference
                    diff = cv2.absdiff(prev_frame, gray)
                    mean_diff = np.mean(diff)
                    
                    # Detect scene change
                    if mean_diff > threshold:
                        timestamp = frame_idx / fps
                        scene_changes.append({
                            'time': timestamp,
                            'frame': frame_idx,
                            'intensity': float(mean_diff)
                        })
                
                prev_frame = gray
                
                # Progress update
                if progress_callback and frame_idx % (sample_rate * 10) == 0:
                    progress = (frame_idx / frame_count) * 100
                    progress_callback(progress)
            
            frame_idx += 1
        
        cap.release()
        
        print(f"✅ Detected {len(scene_changes)} scene changes")
        
        return scene_changes
    
    def detect_faces(
        self,
        video_path: str,
        progress_callback: Optional[callable] = None
    ) -> List[Dict]:
        """
        Detect faces in video for smart cropping
        
        Args:
            video_path: Path to video file
            progress_callback: Callback for progress updates
            
        Returns:
            List of face detections with positions and timestamps
        """
        self._load_face_detector()
        
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        face_detections = []
        frame_idx = 0
        
        # Sample every Nth frame for performance
        sample_rate = max(1, int(fps))  # Sample once per second
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_idx % sample_rate == 0:
                # Convert to grayscale
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                # Detect faces
                faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(30, 30)
                )
                
                if len(faces) > 0:
                    timestamp = frame_idx / fps
                    
                    # Get largest face (main subject)
                    largest_face = max(faces, key=lambda f: f[2] * f[3])
                    x, y, w, h = largest_face
                    
                    face_detections.append({
                        'time': timestamp,
                        'frame': frame_idx,
                        'x': int(x),
                        'y': int(y),
                        'width': int(w),
                        'height': int(h),
                        'center_x': int(x + w / 2),
                        'center_y': int(y + h / 2),
                        'face_count': len(faces)
                    })
                
                # Progress update
                if progress_callback and frame_idx % (sample_rate * 5) == 0:
                    progress = (frame_idx / frame_count) * 100
                    progress_callback(progress)
            
            frame_idx += 1
        
        cap.release()
        
        print(f"✅ Detected faces in {len(face_detections)} frames")
        
        return face_detections
    
    def get_engagement_score(
        self,
        start_time: float,
        end_time: float,
        analysis: Dict
    ) -> float:
        """
        Calculate engagement score for a time segment
        
        Args:
            start_time: Segment start time
            end_time: Segment end time
            analysis: Video analysis results
            
        Returns:
            Engagement score (0-100)
        """
        score = 0.0
        weights = {
            'audio_energy': 0.3,
            'scene_changes': 0.2,
            'face_presence': 0.2,
            'speech_activity': 0.3
        }
        
        # Audio energy score
        audio_data = analysis.get('audio_analysis', {})
        if 'energy_peaks' in audio_data:
            peaks_in_range = [
                p for p in audio_data['energy_peaks']
                if start_time <= p['time'] <= end_time
            ]
            audio_score = min(100, len(peaks_in_range) * 20)
            score += audio_score * weights['audio_energy']
        
        # Scene changes score
        scene_changes = analysis.get('scene_changes', [])
        changes_in_range = [
            s for s in scene_changes
            if start_time <= s['time'] <= end_time
        ]
        scene_score = min(100, len(changes_in_range) * 25)
        score += scene_score * weights['scene_changes']
        
        # Face presence score
        face_detections = analysis.get('face_detections', [])
        faces_in_range = [
            f for f in face_detections
            if start_time <= f['time'] <= end_time
        ]
        face_score = min(100, len(faces_in_range) * 10)
        score += face_score * weights['face_presence']
        
        # Speech activity score
        if 'speech_segments' in audio_data:
            speech_in_range = [
                s for s in audio_data['speech_segments']
                if s['start'] < end_time and s['end'] > start_time
            ]
            total_speech_time = sum(
                min(s['end'], end_time) - max(s['start'], start_time)
                for s in speech_in_range
            )
            segment_duration = end_time - start_time
            speech_ratio = total_speech_time / segment_duration if segment_duration > 0 else 0
            speech_score = speech_ratio * 100
            score += speech_score * weights['speech_activity']
        
        return min(100, score)
