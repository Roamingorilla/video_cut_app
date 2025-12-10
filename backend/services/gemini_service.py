import google.generativeai as genai
from typing import List, Dict, Optional
from config import settings
import json


class GeminiService:
    """Service for AI analysis using Google Gemini"""
    
    def __init__(self):
        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set in environment variables")
        
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
    
    def analyze_transcript_with_timestamps(
        self,
        transcript_data: dict,
        duration: float,
        num_clips: int = 3,
        clip_duration_range: tuple = (20, 60),
        progress_callback: Optional[callable] = None
    ) -> Dict[str, any]:
        """
        Analyze transcript and return EXACT TIMESTAMPS for best segments
        
        Args:
            transcript_data: Full transcript with word-level timestamps
            duration: Video duration in seconds
            num_clips: Number of clips to generate
            clip_duration_range: Min and max duration for each clip
            progress_callback: Callback for progress updates
            
        Returns:
            Analysis with exact time segments to cut
        """
        if progress_callback:
            progress_callback({
                'stage': 'ai_analysis',
                'percent': 10,
                'message': 'AI analyzing transcript for best moments...'
            })
        
        # Extract full text from transcript
        full_text = transcript_data.get('full_text', '')
        
        # Build a timeline view for Gemini
        segments_text = transcript_data.get('segments', [])
        timeline = []
        for seg in segments_text[:50]:  # Limit to first 50 segments to avoid token limits
            start = seg.get('start', 0)
            text = seg.get('text', '').strip()
            timeline.append(f"[{start:.1f}s] {text}")
        
        timeline_str = "\n".join(timeline)
        
        min_dur, max_dur = clip_duration_range
        
        prompt = f"""
You are proffessional YouTuber+editor with 10 years of experience. Analyze this video transcript and identify the {num_clips} BEST segments for viral YouTube Shorts.

VIDEO INFO:
- Total duration: {duration:.0f} seconds
- Desired clip duration: {min_dur}-{max_dur} seconds each

TRANSCRIPT WITH TIMESTAMPS:
{timeline_str}

FULL TEXT:
{full_text[:3000]}  

TASK: Return a JSON with EXACTLY {num_clips} segments. For each segment, provide:

1. **start_time**: Exact start time in seconds (must be within 0-{duration:.0f})
2. **end_time**: Exact end time in seconds (duration should be {min_dur}-{max_dur}s)
3. **title**: Viral title (attention-grabbing, under 60 chars, with emojis)
4. **description**: Engaging description for social media (2-3 sentences)
5. **hashtags**: Array of 5-8 relevant hashtags (without # symbol)
6. **score**: Viral potential score 0-100
7. **reason**: Why this segment is viral-worthy

IMPORTANT RULES:
- Segments must NOT overlap
- Each segment must be {min_dur}-{max_dur} seconds long
- Choose moments with strong hooks, emotional impact, or valuable insights
- Prioritize the BEST moments, not just the first {num_clips} segments
- Return EXACTLY {num_clips} segments

Also include:
- overall_virality_score: 0-100
- content_type: (educational/entertainment/motivational/etc)
- key_topics: Array of main topics

Respond ONLY with valid JSON, no markdown or extra text.
"""
        
        try:
            print(f"🤖 Asking Gemini for {num_clips} segments with exact timestamps...")
            response = self.model.generate_content(prompt)
            
            if progress_callback:
                progress_callback({
                    'stage': 'ai_analysis',
                    'percent': 70,
                    'message': 'Processing AI response...'
                })
            
            # Parse JSON response
            response_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            analysis = json.loads(response_text)
            
            # Validate segments have required fields
            if 'segments' not in analysis or not analysis['segments']:
                print("⚠️ No segments in AI response, using fallback")
                analysis['segments'] = self._generate_fallback_segments(
                    duration, num_clips, clip_duration_range
                )
            else:
                # Validate and fix segment timestamps
                validated_segments = []
                for i, seg in enumerate(analysis['segments'][:num_clips]):
                    start = float(seg.get('start_time', i * 60))
                    end = float(seg.get('end_time', start + 30))
                    
                    # Ensure within bounds
                    start = max(0, min(start, duration - min_dur))
                    end = max(start + min_dur, min(end, duration))
                    end = min(end, start + max_dur)
                    
                    validated_segments.append({
                        'start_time': start,
                        'end_time': end,
                        'duration': end - start,
                        'title': seg.get('title', f'Clip {i+1}'),
                        'description': seg.get('description', 'Amazing moment!'),
                        'hashtags': seg.get('hashtags', ['Shorts', 'Viral', 'Trending']),
                        'score': seg.get('score', 50),
                        'reason': seg.get('reason', 'Engaging content')
                    })
                
                analysis['segments'] = validated_segments
            
            if progress_callback:
                progress_callback({
                    'stage': 'ai_analysis_complete',
                    'percent': 100,
                    'message': 'AI analysis complete (1 API call)'
                })
            
            print(f"✅ AI returned {len(analysis['segments'])} segments with exact timestamps")
            for i, seg in enumerate(analysis['segments']):
                print(f"   Segment {i+1}: {seg['start_time']:.1f}s - {seg['end_time']:.1f}s ({seg['duration']:.1f}s)")
            
            return analysis
            
        except json.JSONDecodeError as e:
            print(f"⚠️ Failed to parse AI response: {e}")
            print(f"Response: {response.text[:500]}...")
            return self._get_default_analysis_with_timestamps(duration, num_clips, clip_duration_range)
        except Exception as e:
            print(f"⚠️ AI analysis failed: {str(e)}")
            return self._get_default_analysis_with_timestamps(duration, num_clips, clip_duration_range)
    
    def score_segment(
        self,
        segment_text: str,
        context: str = ""
    ) -> float:
        """
        Score a specific segment for viral potential
        
        Args:
            segment_text: Text of the segment
            context: Additional context about the video
            
        Returns:
            Score from 0-100
        """
        prompt = f"""
Rate this video segment for viral YouTube Shorts potential (0-100).

Context: {context}

Segment:
{segment_text}

Consider:
- Hook strength (first 3 seconds)
- Emotional impact
- Quotability
- Visual potential
- Shareability

Respond with ONLY a number between 0-100, nothing else.
"""
        
        try:
            response = self.model.generate_content(prompt)
            score_text = response.text.strip()
            
            # Extract number from response
            import re
            numbers = re.findall(r'\d+', score_text)
            if numbers:
                score = min(100, max(0, int(numbers[0])))
                return score
            
            return 50.0  # Default if parsing fails
            
        except Exception as e:
            print(f"⚠️ Segment scoring failed: {str(e)}")
            return 50.0
    
    def generate_title_suggestions(
        self,
        segment_text: str,
        count: int = 3
    ) -> List[str]:
        """
        Generate viral title suggestions for a segment
        
        Args:
            segment_text: Text of the segment
            count: Number of titles to generate
            
        Returns:
            List of title suggestions
        """
        prompt = f"""
Generate {count} viral YouTube Shorts titles for this content.

Content:
{segment_text}

Make them:
- Attention-grabbing
- Under 60 characters
- Include emojis where appropriate
- Create curiosity or emotion

Respond with ONLY the titles, one per line, no numbering or extra text.
"""
        
        try:
            response = self.model.generate_content(prompt)
            titles = [
                line.strip() 
                for line in response.text.strip().split('\n') 
                if line.strip()
            ]
            return titles[:count]
            
        except Exception as e:
            print(f"⚠️ Title generation failed: {str(e)}")
            return ["Amazing Moment 🔥", "You Won't Believe This! 😱", "Must Watch! 👀"]
    
    
    def _generate_fallback_segments(self, duration: float, num_clips: int, clip_duration_range: tuple) -> List[Dict]:
        """Generate fallback segments with timestamps when AI fails"""
        min_dur, max_dur = clip_duration_range
        segments = []
        
        # Distribute clips evenly across video duration
        interval = duration / (num_clips + 1)
        
        for i in range(num_clips):
            start = interval * (i + 1) - (min_dur / 2)
            start = max(0, min(start, duration - min_dur))
            end = start + min_dur
            
            segments.append({
                'start_time': start,
                'end_time': end,
                'duration': end - start,
                'title': f"Amazing Moment {i+1} 🔥",
                'description': "Check out this amazing moment! Don't miss it! 🎬",
                'hashtags': ['Shorts', 'Viral', 'Trending', 'FYP', 'MustWatch'],
                'score': 50 + (i * 5),
                'reason': "Engaging content"
            })
        
        return segments
    
    def _get_default_analysis_with_timestamps(self, duration: float, num_clips: int, clip_duration_range: tuple) -> Dict:
        """Return default analysis with timestamps when AI fails"""
        return {
            'overall_virality_score': 50,
            'key_topics': ['General content'],
            'content_type': 'general',
            'segments': self._generate_fallback_segments(duration, num_clips, clip_duration_range)
        }
    
    def _generate_default_segments(self, num_clips: int) -> List[Dict]:
        """Generate default segment data when AI fails (legacy)"""
        segments = []
        for i in range(num_clips):
            segments.append({
                'score': 50 + (i * 5),
                'title': f"Amazing Moment {i+1} 🔥",
                'alternative_titles': [
                    f"You Won't Believe This! 😱",
                    f"Must Watch! 👀"
                ],
                'reason': "Engaging content",
                'suggested_start_time': None,
                'suggested_duration': 30
            })
        return segments
    
    def _get_default_analysis(self, num_clips: int = 5) -> Dict:
        """Return default analysis when AI fails (legacy)"""
        return {
            'overall_virality_score': 50,
            'key_topics': ['General content'],
            'emotional_moments': [],
            'hook_potential': 50,
            'quotable_moments': [],
            'recommended_clip_count': num_clips,
            'content_type': 'general',
            'target_audience': 'General audience',
            'viral_elements': ['Engaging content'],
            'segments': self._generate_default_segments(num_clips),
            'segment_titles': [f"Amazing Moment {i+1} 🔥" for i in range(num_clips)]
        }
