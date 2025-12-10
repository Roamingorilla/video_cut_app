from typing import List, Dict, Tuple
from config import settings
import numpy as np


class SegmentExtractor:
    """Service for extracting optimal video segments for shorts"""
    
    def __init__(self):
        self.min_duration = settings.MIN_CLIP_DURATION
        self.max_duration = settings.MAX_CLIP_DURATION
    
    def extract_segments(
        self,
        video_analysis: Dict,
        transcription: Dict,
        ai_analysis: Dict,
        num_clips: int = 5,
        clip_duration_range: Tuple[int, int] = None
    ) -> List[Dict]:
        """
        Extract optimal segments for viral shorts
        
        Args:
            video_analysis: Results from VideoAnalyzer
            transcription: Results from TranscriptionService
            ai_analysis: Results from GeminiService
            num_clips: Number of clips to extract
            clip_duration_range: (min, max) duration in seconds
            
        Returns:
            List of segment dictionaries with start, end, score, and metadata
        """
        if clip_duration_range:
            min_dur, max_dur = clip_duration_range
        else:
            min_dur, max_dur = self.min_duration, self.max_duration
        
        print(f"🎬 Extracting {num_clips} segments ({min_dur}-{max_dur}s each)")
        
        video_duration = video_analysis['video_info']['duration']
        
        # Generate candidate segments
        candidates = self._generate_candidates(
            video_duration,
            min_dur,
            max_dur,
            video_analysis,
            transcription
        )
        
        # Score each candidate
        scored_candidates = []
        for candidate in candidates:
            score = self._score_segment(
                candidate,
                video_analysis,
                transcription,
                ai_analysis
            )
            
            candidate['score'] = score
            scored_candidates.append(candidate)
        
        # Sort by score and remove overlaps
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)
        final_segments = self._remove_overlaps(scored_candidates, num_clips)
        
        # Sort by start time for output
        final_segments.sort(key=lambda x: x['start'])
        
        print(f"✅ Extracted {len(final_segments)} segments")
        for i, seg in enumerate(final_segments):
            print(f"   Segment {i+1}: {seg['start']:.1f}s - {seg['end']:.1f}s "
                  f"(score: {seg['score']:.1f})")
        
        return final_segments
    
    def _generate_candidates(
        self,
        video_duration: float,
        min_dur: int,
        max_dur: int,
        video_analysis: Dict,
        transcription: Dict
    ) -> List[Dict]:
        """Generate candidate segments based on various signals"""
        candidates = []
        
        # Strategy 1: Speech-based segments (align with sentences)
        for segment in transcription.get('segments', []):
            start = segment['start']
            end = segment['end']
            duration = end - start
            
            # If segment is too short, extend it
            if duration < min_dur:
                end = min(start + max_dur, video_duration)
            
            # If segment is too long, split it
            if duration > max_dur:
                # Create multiple segments
                current_start = start
                while current_start < end:
                    current_end = min(current_start + max_dur, end)
                    if current_end - current_start >= min_dur:
                        candidates.append({
                            'start': current_start,
                            'end': current_end,
                            'duration': current_end - current_start,
                            'type': 'speech_based'
                        })
                    current_start += max_dur * 0.7  # 30% overlap
            else:
                candidates.append({
                    'start': start,
                    'end': end,
                    'duration': duration,
                    'type': 'speech_based'
                })
        
        # Strategy 2: Energy peak-based segments
        audio_data = video_analysis.get('audio_analysis', {})
        if 'energy_peaks' in audio_data:
            for peak in audio_data['energy_peaks']:
                peak_time = peak['time']
                
                # Center segment around peak
                start = max(0, peak_time - max_dur / 2)
                end = min(video_duration, start + max_dur)
                
                # Adjust start if we hit the end
                if end - start < min_dur:
                    start = max(0, end - max_dur)
                
                if end - start >= min_dur:
                    candidates.append({
                        'start': start,
                        'end': end,
                        'duration': end - start,
                        'type': 'energy_peak'
                    })
        
        # Strategy 3: Scene change-based segments
        scene_changes = video_analysis.get('scene_changes', [])
        for i, scene in enumerate(scene_changes):
            scene_time = scene['time']
            
            # Start segment at scene change
            start = scene_time
            end = min(video_duration, start + max_dur)
            
            if end - start >= min_dur:
                candidates.append({
                    'start': start,
                    'end': end,
                    'duration': end - start,
                    'type': 'scene_based'
                })
        
        # Strategy 4: Sliding window across entire video
        step_size = max_dur * 0.5  # 50% overlap
        current_start = 0
        
        while current_start < video_duration - min_dur:
            end = min(current_start + max_dur, video_duration)
            
            if end - current_start >= min_dur:
                candidates.append({
                    'start': current_start,
                    'end': end,
                    'duration': end - current_start,
                    'type': 'sliding_window'
                })
            
            current_start += step_size
        
        return candidates
    
    def _score_segment(
        self,
        segment: Dict,
        video_analysis: Dict,
        transcription: Dict,
        ai_analysis: Dict
    ) -> float:
        """
        Score a segment based on multiple factors
        
        Returns:
            Score from 0-100
        """
        start = segment['start']
        end = segment['end']
        duration = segment['duration']
        
        scores = {
            'engagement': 0,
            'hook': 0,
            'speech_quality': 0,
            'duration': 0,
            'ai_score': 0
        }
        
        weights = {
            'engagement': 0.3,
            'hook': 0.25,
            'speech_quality': 0.2,
            'duration': 0.1,
            'ai_score': 0.15
        }
        
        # 1. Engagement score from video analysis
        from services.video_analyzer import VideoAnalyzer
        analyzer = VideoAnalyzer()
        scores['engagement'] = analyzer.get_engagement_score(start, end, video_analysis)
        
        # 2. Hook score (first 3 seconds are critical)
        hook_end = min(start + 3, end)
        scores['hook'] = analyzer.get_engagement_score(start, hook_end, video_analysis)
        
        # 3. Speech quality score
        words_in_segment = [
            w for w in transcription.get('words', [])
            if start <= w['start'] <= end
        ]
        
        if words_in_segment:
            avg_confidence = np.mean([w.get('probability', 0.5) for w in words_in_segment])
            word_density = len(words_in_segment) / duration if duration > 0 else 0
            
            # Ideal word density: 2-3 words per second
            density_score = 100 * (1 - abs(word_density - 2.5) / 2.5)
            density_score = max(0, min(100, density_score))
            
            scores['speech_quality'] = (avg_confidence * 100 * 0.5) + (density_score * 0.5)
        else:
            scores['speech_quality'] = 0
        
        # 4. Duration score (prefer middle of range)
        ideal_duration = (self.min_duration + self.max_duration) / 2
        duration_diff = abs(duration - ideal_duration)
        scores['duration'] = max(0, 100 - (duration_diff / ideal_duration * 100))
        
        # 5. AI virality score (if available)
        virality_score = ai_analysis.get('overall_virality_score', 50)
        scores['ai_score'] = virality_score
        
        # Calculate weighted total
        total_score = sum(scores[key] * weights[key] for key in scores)
        
        return total_score
    
    def _remove_overlaps(
        self,
        segments: List[Dict],
        max_count: int
    ) -> List[Dict]:
        """
        Remove overlapping segments, keeping highest scored ones
        
        Args:
            segments: List of scored segments (sorted by score descending)
            max_count: Maximum number of segments to return
            
        Returns:
            List of non-overlapping segments
        """
        selected = []
        
        for segment in segments:
            if len(selected) >= max_count:
                break
            
            # Check for overlap with already selected segments
            has_overlap = False
            for selected_seg in selected:
                # Check if segments overlap
                if not (segment['end'] <= selected_seg['start'] or 
                       segment['start'] >= selected_seg['end']):
                    has_overlap = True
                    break
            
            if not has_overlap:
                selected.append(segment)
        
        return selected
