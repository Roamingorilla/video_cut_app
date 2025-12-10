"""
Beat detection service for synchronizing subtitles with music beats

This service analyzes audio to detect beats and provides timing data
for synchronizing subtitle animations with music.
"""

from typing import List, Dict, Optional, Tuple
import numpy as np
import os


class BeatDetector:
    """Detects beats in audio for subtitle synchronization"""
    
    def __init__(self):
        """Initialize beat detector"""
        self.librosa_available = False
        
        try:
            import librosa
            self.librosa = librosa
            self.librosa_available = True
            print("✅ librosa loaded successfully for beat detection")
        except ImportError:
            print("⚠️ librosa not available. Beat sync features will be disabled.")
            print("   Install with: pip install librosa")
    
    def detect_beats(
        self,
        audio_path: str,
        sensitivity: float = 0.5
    ) -> List[float]:
        """
        Detect beat timestamps in audio file
        
        Args:
            audio_path: Path to audio/video file
            sensitivity: Beat detection sensitivity (0.1=few beats, 1.0=many beats)
            
        Returns:
            List of beat timestamps in seconds
        """
        if not self.librosa_available:
            print("⚠️ Beat detection skipped - librosa not available")
            return []
        
        if not os.path.exists(audio_path):
            print(f"⚠️ Audio file not found: {audio_path}")
            return []
        
        try:
            print(f"🎵 Detecting beats in {audio_path}")
            
            # Load audio file
            y, sr = self.librosa.load(audio_path, sr=None)
            
            # Detect beats using librosa
            tempo, beat_frames = self.librosa.beat.beat_track(
                y=y,
                sr=sr,
                units='frames'
            )
            
            # Convert frames to timestamps
            beat_times = self.librosa.frames_to_time(beat_frames, sr=sr)
            
            # Apply sensitivity filter
            if sensitivity < 0.5:
                # Lower sensitivity = fewer beats (keep every nth beat)
                step = int(1 / (sensitivity * 2))
                beat_times = beat_times[::step]
            elif sensitivity > 0.7:
                # Higher sensitivity = more beats (add onset detection)
                onset_frames = self.librosa.onset.onset_detect(
                    y=y,
                    sr=sr,
                    units='frames'
                )
                onset_times = self.librosa.frames_to_time(onset_frames, sr=sr)
                
                # Combine beats and onsets
                all_times = np.concatenate([beat_times, onset_times])
                all_times = np.unique(np.sort(all_times))
                beat_times = all_times
            
            print(f"✅ Detected {len(beat_times)} beats (tempo: {tempo:.1f} BPM)")
            
            return beat_times.tolist()
            
        except Exception as e:
            print(f"⚠️ Beat detection failed: {str(e)}")
            return []
    
    def get_nearest_beat(
        self,
        timestamp: float,
        beat_times: List[float],
        max_distance: float = 0.5
    ) -> Optional[float]:
        """
        Get the nearest beat to a given timestamp
        
        Args:
            timestamp: Target timestamp in seconds
            beat_times: List of beat timestamps
            max_distance: Maximum distance to consider (seconds)
            
        Returns:
            Nearest beat timestamp, or None if no beat within max_distance
        """
        if not beat_times:
            return None
        
        # Find nearest beat
        beat_array = np.array(beat_times)
        distances = np.abs(beat_array - timestamp)
        nearest_idx = np.argmin(distances)
        
        if distances[nearest_idx] <= max_distance:
            return beat_times[nearest_idx]
        
        return None
    
    def sync_words_to_beats(
        self,
        words: List[Dict],
        beat_times: List[float],
        offset: float = 0.0
    ) -> List[Dict]:
        """
        Synchronize words to nearest beats
        
        Args:
            words: List of word dictionaries with 'start', 'end', 'word' keys
            beat_times: List of beat timestamps
            offset: Timing offset in seconds (positive = delay, negative = advance)
            
        Returns:
            List of words with added 'beat_sync' field indicating if word is on a beat
        """
        if not beat_times:
            # No beats detected, return words unchanged
            return [{**w, 'beat_sync': False, 'beat_time': None} for w in words]
        
        synced_words = []
        
        for word_data in words:
            word_start = word_data['start'] + offset
            
            # Find nearest beat
            nearest_beat = self.get_nearest_beat(word_start, beat_times, max_distance=0.3)
            
            synced_words.append({
                **word_data,
                'beat_sync': nearest_beat is not None,
                'beat_time': nearest_beat
            })
        
        return synced_words
    
    def calculate_tempo(
        self,
        beat_times: List[float]
    ) -> float:
        """
        Calculate tempo (BPM) from beat timestamps
        
        Args:
            beat_times: List of beat timestamps
            
        Returns:
            Tempo in beats per minute
        """
        if len(beat_times) < 2:
            return 120.0  # Default tempo
        
        # Calculate intervals between beats
        intervals = np.diff(beat_times)
        
        # Calculate average interval
        avg_interval = np.median(intervals)
        
        # Convert to BPM
        tempo = 60.0 / avg_interval if avg_interval > 0 else 120.0
        
        return tempo
    
    def get_beat_intervals(
        self,
        beat_times: List[float]
    ) -> List[Tuple[float, float]]:
        """
        Get intervals between beats
        
        Args:
            beat_times: List of beat timestamps
            
        Returns:
            List of (start, end) tuples for each beat interval
        """
        if len(beat_times) < 2:
            return []
        
        intervals = []
        for i in range(len(beat_times) - 1):
            intervals.append((beat_times[i], beat_times[i + 1]))
        
        return intervals
