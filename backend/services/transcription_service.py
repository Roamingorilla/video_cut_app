import whisper
from typing import List, Dict, Optional
import os
from config import settings


class TranscriptionService:
    """Service for transcribing audio using OpenAI Whisper"""
    
    def __init__(self):
        self.model = None
        self.model_size = settings.WHISPER_MODEL
        
    def _load_model(self):
        """Lazy load the Whisper model"""
        if self.model is None:
            print(f"🤖 Loading Whisper model: {self.model_size}")
            self.model = whisper.load_model(self.model_size)
            print("✅ Whisper model loaded")
    
    def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, any]:
        """
        Transcribe audio file
        
        Args:
            audio_path: Path to audio/video file
            language: Language code (e.g., 'en', 'es'). Auto-detect if None
            progress_callback: Callback for progress updates
            
        Returns:
            Dictionary with transcription data
        """
        self._load_model()
        
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        print(f"🎤 Transcribing audio from {audio_path}")
        
        if progress_callback:
            progress_callback({
                'stage': 'transcribing',
                'percent': 0,
                'message': 'Starting transcription...'
            })
        
        # Transcribe with word-level timestamps
        result = self.model.transcribe(
            audio_path,
            language=language,
            word_timestamps=True,
            verbose=False
        )
        
        # Process segments
        transcription_data = {
            'language': result.get('language', 'en'),
            'language_probability': 1.0,  # OpenAI Whisper doesn't provide this
            'duration': 0,  # Will be calculated from segments
            'segments': [],
            'words': [],
            'full_text': result['text']
        }
        
        # Process segments
        for i, segment in enumerate(result.get('segments', [])):
            segment_data = {
                'id': segment.get('id', i),
                'start': segment['start'],
                'end': segment['end'],
                'text': segment['text'].strip(),
                'words': []
            }
            
            # Update duration
            if segment['end'] > transcription_data['duration']:
                transcription_data['duration'] = segment['end']
            
            # Extract word-level timestamps if available
            if 'words' in segment:
                for word in segment['words']:
                    word_data = {
                        'word': word['word'].strip(),
                        'start': word['start'],
                        'end': word['end'],
                        'probability': word.get('probability', 1.0)
                    }
                    segment_data['words'].append(word_data)
                    transcription_data['words'].append(word_data)
            
            transcription_data['segments'].append(segment_data)
            
            # Progress update
            if progress_callback and i % 10 == 0:
                total_segments = len(result.get('segments', []))
                progress_callback({
                    'stage': 'transcribing',
                    'percent': min(95, int((i / max(1, total_segments)) * 100)),
                    'message': f'Processing segment {i}...'
                })
        
        if progress_callback:
            progress_callback({
                'stage': 'transcription_complete',
                'percent': 100,
                'message': 'Transcription complete'
            })
        
        # Check if transcription is empty or has minimal content
        word_count = len(transcription_data['words'])
        text_length = len(transcription_data['full_text'].strip())
        
        if word_count == 0 or text_length < 10:
            print(f"⚠️ Warning: Minimal or no speech detected (words: {word_count}, text length: {text_length})")
            print("   This might be a music-only or instrumental video")
            # Add a flag to indicate this is a low-speech video
            transcription_data['low_speech'] = True
            transcription_data['warning'] = 'Minimal or no speech detected. This may be a music-only video.'
        else:
            transcription_data['low_speech'] = False
        
        print(f"✅ Transcription complete: {len(transcription_data['segments'])} segments, "
              f"{len(transcription_data['words'])} words")
        
        return transcription_data
    
    def get_transcript_at_time(
        self,
        transcription: Dict,
        start_time: float,
        end_time: float
    ) -> str:
        """
        Get transcript text for a specific time range
        
        Args:
            transcription: Transcription data from transcribe()
            start_time: Start time in seconds
            end_time: End time in seconds
            
        Returns:
            Transcript text for the time range
        """
        relevant_segments = [
            seg for seg in transcription['segments']
            if seg['start'] < end_time and seg['end'] > start_time
        ]
        
        return ' '.join(seg['text'] for seg in relevant_segments)
    
    def get_words_at_time(
        self,
        transcription: Dict,
        start_time: float,
        end_time: float
    ) -> List[Dict]:
        """
        Get word-level data for a specific time range
        
        Args:
            transcription: Transcription data from transcribe()
            start_time: Start time in seconds
            end_time: End time in seconds
            
        Returns:
            List of word dictionaries with timestamps
        """
        return [
            word for word in transcription['words']
            if word['start'] >= start_time and word['end'] <= end_time
        ]
