import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from typing import List, Dict, Optional
import os
import shutil
import math
from config import settings
from models import SubtitleConfig
from services.ai_keyword_detector import AIKeywordDetector
from services.beat_detector import BeatDetector
import re


class SubtitleRenderer:
    """Advanced subtitle renderer with 8 viral styles"""
    
    # Time tolerance for timestamp matching (80ms window)
    TIME_TOLERANCE = 0.08
    
    def __init__(self, config: Optional[SubtitleConfig] = None):
        """Initialize subtitle renderer with configuration"""
        self.config = config or SubtitleConfig()
        self.font_size = self.config.font_size
        self.font_color = self._parse_color(self.config.text_color)
        self.outline_color = self._parse_color(self.config.outline_color)
        self.outline_width = self.config.outline_width
        
        # Initialize AI and beat detection services
        self.keyword_detector = AIKeywordDetector() if self.config.ai_keyword_detection else None
        self.beat_detector = BeatDetector() if self.config.beat_sync_enabled else None
        
        # Beat timing data (populated during video processing)
        self.beat_times = []
        
        # Emoji mappings for sentiment
        self.sentiment_emojis = {
            'positive': ['😊', '🎉', '✨', '🔥', '💪', '👏', '🌟', '💯'],
            'negative': ['😢', '😔', '💔', '😞', '😤', '😠'],
            'surprise': ['😮', '😲', '🤯', '😱', '🙀'],
            'question': ['🤔', '❓', '🧐'],
            'celebration': ['🎊', '🎈', '🥳', '🍾'],
            'money': ['💰', '💵', '💸', '🤑'],
            'love': ['❤️', '💕', '💖', '😍'],
            'fire': ['🔥', '💥', '⚡'],
        }
        
        # Keywords that trigger specific emojis
        self.keyword_emojis = {
            'money': '💰', 'dollar': '💵', 'cash': '💸',
            'love': '❤️', 'heart': '💕',
            'fire': '🔥', 'hot': '🔥', 'amazing': '🔥',
            'wow': '😮', 'omg': '😱',
            'yes': '✅', 'no': '❌',
            'think': '🤔', 'question': '❓',
            'celebrate': '🎉', 'party': '🎊',
            'strong': '💪', 'power': '💪',
            'star': '⭐', 'shine': '✨',
            'perfect': '💯', 'hundred': '💯',
        }
    
    def _parse_color(self, color_str: str) -> tuple:
        """Parse color string to RGB/RGBA tuple"""
        color_str = color_str.strip().lower()
        
        # Named colors
        color_map = {
            'white': (255, 255, 255),
            'black': (0, 0, 0),
            'red': (255, 0, 0),
            'green': (0, 255, 0),
            'blue': (0, 0, 255),
            'yellow': (255, 255, 0),
            'cyan': (0, 255, 255),
            'magenta': (255, 0, 255),
            'gray': (128, 128, 128),
            'grey': (128, 128, 128),
            'orange': (255, 165, 0),
            'purple': (128, 0, 128),
            'pink': (255, 192, 203),
            'gold': (255, 215, 0),
        }
        
        if color_str in color_map:
            return color_map[color_str]
        
        # Hex color (#RGB or #RRGGBB)
        if color_str.startswith('#'):
            hex_color = color_str[1:]
            if len(hex_color) == 3:
                # Expand short form
                hex_color = ''.join([c*2 for c in hex_color])
            if len(hex_color) == 6:
                return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        # RGB/RGBA format
        rgb_match = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)', color_str)
        if rgb_match:
            r, g, b = int(rgb_match.group(1)), int(rgb_match.group(2)), int(rgb_match.group(3))
            if rgb_match.group(4):  # RGBA
                a = int(float(rgb_match.group(4)) * 255) if '.' in rgb_match.group(4) else int(rgb_match.group(4))
                return (r, g, b, a)
            return (r, g, b)
        
        # Default to white if parsing fails
        return (255, 255, 255)
    
    def _calculate_y_position(self, frame_height: int) -> int:
        """Calculate Y position based on configuration"""
        if self.config.position == "top":
            return int(frame_height * 0.15)
        elif self.config.position == "center":
            return int(frame_height * 0.50)
        elif self.config.position == "bottom":
            return int(frame_height * 0.75)
        else:  # custom
            return int(frame_height * (self.config.position_y_percent / 100))
    
    def _get_font_path(self, font_family: str) -> str:
        """Get system font path for the specified font family"""
        # Windows font paths
        font_map = {
            'arial': 'arial.ttf',
            'arial bold': 'arialbd.ttf',
            'times new roman': 'times.ttf',
            'courier new': 'cour.ttf',
            'verdana': 'verdana.ttf',
            'georgia': 'georgia.ttf',
            'comic sans ms': 'comic.ttf',
            'impact': 'impact.ttf',
            'montserrat': 'Montserrat-ExtraBold.ttf',
        }
        
        font_key = font_family.lower()
        font_file = font_map.get(font_key, 'arialbd.ttf')
        
        # Try Windows fonts directory
        windows_font_path = os.path.join('C:', 'Windows', 'Fonts', font_file)
        if os.path.exists(windows_font_path):
            return windows_font_path
        
        # Fallback to just the filename (PIL will search system paths)
        return font_file
    
    def _time_match(self, start: float, end: float, current_time: float) -> bool:
        """Check if current time matches word timestamp with tolerance"""
        return (start - self.TIME_TOLERANCE) <= current_time <= (end + self.TIME_TOLERANCE)
    
    def _normalize_words(self, words: List[Dict]) -> List[Dict]:
        """Normalize word format from different STT engines"""
        normalized = []
        for w in words:
            normalized.append({
                "word": w.get("word") or w.get("text", ""),
                "start": float(w.get("start", 0)),
                "end": float(w.get("end", 0)),
                **w  # Keep other fields
            })
        return normalized
    
    def create_subtitle_video(
        self,
        video_path: str,
        output_path: str,
        words: List[Dict],
        style: str = None,
        progress_callback: Optional[callable] = None
    ) -> str:
        """
        Create video with advanced subtitle styles
        
        Args:
            video_path: Path to input video
            output_path: Path for output video
            words: List of word dictionaries with timestamps
            style: Subtitle style (overrides config if provided)
            progress_callback: Callback for progress updates
            
        Returns:
            Path to output video
        """
        print(f"📝 Adding subtitles to video: {video_path}")
        
        # Use provided style or config style
        active_style = style or self.config.style
        
        # Normalize word format from STT
        words = self._normalize_words(words)
        print(f"✅ Normalized {len(words)} words for subtitle rendering")
        
        # Verify timestamp health
        if words:
            start_times = [w['start'] for w in words]
            first_word = min(start_times)
            last_word = max(w['end'] for w in words)
            print(f"🔍 Subtitle Time Range: {first_word:.2f}s - {last_word:.2f}s")
            
            if first_word > 600: # Heuristic check for un-normalized timestamps
                 print(f"⚠️ CRITICAL WARNING: Subtitle timestamps seem absolute (e.g. {first_word:.2f}s) but clip starts at 0s. Normalization might have failed.")

        
        # If subtitles are disabled, just copy the video
        if not self.config.enabled:
            print("⏭️ Subtitles disabled, copying video without subtitles")
            shutil.copy(video_path, output_path)
            if progress_callback:
                progress_callback({
                    'stage': 'subtitles_complete',
                    'percent': 100,
                    'message': 'Video processed without subtitles'
                })
            return output_path
        
        if progress_callback:
            progress_callback({
                'stage': 'adding_subtitles',
                'percent': 5,
                'message': f'Preparing {active_style} subtitle rendering...'
            })
        
        # Detect beats if beat sync is enabled
        if self.config.beat_sync_enabled and self.beat_detector:
            print(f"🎵 Detecting beats for {active_style} style...")
            self.beat_times = self.beat_detector.detect_beats(
                video_path,
                sensitivity=self.config.beat_sensitivity
            )
            if self.beat_times:
                words = self.beat_detector.sync_words_to_beats(
                    words,
                    self.beat_times,
                    offset=self.config.beat_sync_offset
                )
        
        # Detect keywords if AI detection is enabled
        if self.config.ai_keyword_detection and self.keyword_detector:
            print(f"🤖 Detecting keywords for {active_style} style...")
            words = self.keyword_detector.detect_keywords(
                words,
                sensitivity=self.config.keyword_sensitivity
            )
        
        if progress_callback:
            progress_callback({
                'stage': 'adding_subtitles',
                'percent': 10,
                'message': 'Processing video frames...'
            })
        
        # Open video
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Create video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        temp_output = output_path.replace('.mp4', '_temp.mp4')
        out = cv2.VideoWriter(temp_output, fourcc, fps, (width, height))
        
        # Process each frame
        frame_idx = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            current_time = frame_idx / fps
            
            # Get words to display at current time
            current_words = self._get_words_at_time(words, current_time, active_style)
            
            # Debug logging every second
            if frame_idx % int(fps) == 0:
                print(f"⏱️  Time: {current_time:.2f}s, words_shown: {len(current_words)}")
            
            if current_words:
                # Render subtitles on frame based on style
                frame = self._render_subtitles_on_frame(
                    frame,
                    current_words,
                    current_time,
                    active_style
                )
            
            out.write(frame)
            frame_idx += 1
            
            # Progress update
            if progress_callback and frame_idx % int(fps * 2) == 0:
                progress = int((frame_idx / frame_count) * 90)
                progress_callback({
                    'stage': 'adding_subtitles',
                    'percent': 10 + progress,
                    'message': f'Rendering {active_style} subtitles... {progress}%'
                })
        
        cap.release()
        out.release()
        
        # Add audio back using FFmpeg
        if progress_callback:
            progress_callback({
                'stage': 'adding_subtitles',
                'percent': 95,
                'message': 'Adding audio...'
            })
        
        self._add_audio(video_path, temp_output, output_path)
        
        # Clean up temp file
        if os.path.exists(temp_output):
            os.remove(temp_output)
        
        if progress_callback:
            progress_callback({
                'stage': 'subtitles_complete',
                'percent': 100,
                'message': f'{active_style.title()} subtitles added successfully'
            })
        
        print(f"✅ Subtitles added: {output_path}")
        
        return output_path
    
    def _get_words_at_time(
        self,
        words: List[Dict],
        current_time: float,
        style: str
    ) -> List[Dict]:
        """Get words to display at current time based on style"""
        current_words = []
        
        # Different styles show different numbers of words
        if style == 'karaoke':
            # Show current word + next 1-2 words
            for i, word in enumerate(words):
                if self._time_match(word['start'], word['end'], current_time):
                    current_words.append({**word, 'highlight': True, 'current': True})
                    # Add next words for context
                    for j in range(1, min(3, len(words) - i)):
                        current_words.append({**words[i + j], 'highlight': False, 'current': False})
                    break
        
        elif style == 'bold_hook':
            # First few seconds: show larger chunks
            if current_time < self.config.hook_duration:
                # Show 1-2 words at a time with emphasis
                for i, word in enumerate(words):
                    if self._time_match(word['start'], word['end'], current_time):
                        current_words.append({**word, 'highlight': True, 'is_hook': True})
                        if i + 1 < len(words):
                            current_words.append({**words[i + 1], 'highlight': False, 'is_hook': True})
                        break
            else:
                # Regular karaoke style after hook
                for i, word in enumerate(words):
                    if self._time_match(word['start'], word['end'], current_time):
                        current_words.append({**word, 'highlight': True, 'is_hook': False})
                        break
        
        elif style in ['minimal_clean', 'colored_highlight', 'ai_highlight', 'emphasis']:
            # Show max_words_per_line words
            for i, word in enumerate(words):
                if self._time_match(word['start'], word['end'], current_time):
                    # Collect words for this line
                    line_words = [word]
                    for j in range(1, self.config.max_words_per_line):
                        if i + j < len(words):
                            next_word = words[i + j]
                            # Only add if within reasonable time window
                            if next_word['start'] - word['start'] < 2.0:
                                line_words.append(next_word)
                    
                    # Mark current word as highlighted
                    for w in line_words:
                        is_current = self._time_match(w['start'], w['end'], current_time)
                        current_words.append({**w, 'highlight': is_current})
                    break
        
        elif style in ['animated_popup', 'beat_sync']:
            # Show one word at a time with animations
            for word in words:
                if self._time_match(word['start'], word['end'], current_time):
                    current_words.append({**word, 'highlight': True})
                    break
        
        else:
            # Default: show current word
            for word in words:
                if self._time_match(word['start'], word['end'], current_time):
                    current_words.append({**word, 'highlight': True})
                    break
        
        return current_words
    
    def _render_subtitles_on_frame(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float,
        style: str
    ) -> np.ndarray:
        """Route to appropriate style renderer"""
        
        # Map styles to rendering methods
        style_renderers = {
            'karaoke': self._render_karaoke_style,
            'ai_highlight': self._render_ai_highlight_style,
            'bold_hook': self._render_bold_hook_style,
            'animated_popup': self._render_animated_popup_style,
            'colored_highlight': self._render_colored_highlight_style,
            'minimal_clean': self._render_minimal_clean_style,
            'beat_sync': self._render_beat_sync_style,
            'emphasis': self._render_emphasis_style,
        }
        
        renderer = style_renderers.get(style, self._render_karaoke_style)
        return renderer(frame, words, current_time)
    
    def _render_karaoke_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render karaoke-style word-by-word subtitles (Opus Clip style)"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            font = ImageFont.truetype(font_path, self.font_size)
            font_bold = ImageFont.truetype(font_path, self.font_size + 6)
        except Exception as e:
            print(f"⚠️ Font load failed: {e}, using fallback with forced size")
            font = ImageFont.load_default()
            self.font_size = max(48, self.font_size)  # Force visibility
            font_bold = font
        
        # Calculate total width for centering
        total_width = 0
        for word_data in words:
            current_font = font_bold if word_data.get('highlight') else font
            bbox = draw.textbbox((0, 0), word_data['word'], font=current_font)
            total_width += (bbox[2] - bbox[0]) + 15
        
        x_offset = (width - total_width) // 2
        
        # Render each word
        for word_data in words:
            word = word_data['word'].strip()
            is_highlight = word_data.get('highlight', False)
            current_font = font_bold if is_highlight else font
            
            bbox = draw.textbbox((x_offset, y_position), word, font=current_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Draw background for highlighted word (karaoke style)
            if is_highlight and self.config.background_enabled:
                padding = 12
                bg_bbox = [
                    x_offset - padding,
                    y_position - padding,
                    x_offset + text_width + padding,
                    y_position + text_height + padding
                ]
                bg_color = self._parse_color(self.config.background_color)
                draw.rounded_rectangle(bg_bbox, radius=10, fill=bg_color)
            
            # Draw text outline
            for adj_x in range(-self.outline_width, self.outline_width + 1):
                for adj_y in range(-self.outline_width, self.outline_width + 1):
                    draw.text(
                        (x_offset + adj_x, y_position + adj_y),
                        word,
                        font=current_font,
                        fill=self.outline_color
                    )
            
            # Draw main text
            text_color = (0, 0, 0) if is_highlight else self.font_color
            draw.text((x_offset, y_position), word, font=current_font, fill=text_color)
            
            x_offset += text_width + 15
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_ai_highlight_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render AI-highlighted captions with keyword emphasis"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            font = ImageFont.truetype(font_path, self.font_size)
            font_bold = ImageFont.truetype(font_path, self.font_size + 8)
        except:
            font = ImageFont.load_default()
            font_bold = font
        
        # Calculate total width
        total_width = 0
        for word_data in words:
            is_keyword = word_data.get('is_keyword', False)
            current_font = font_bold if is_keyword else font
            bbox = draw.textbbox((0, 0), word_data['word'], font=current_font)
            total_width += (bbox[2] - bbox[0]) + 12
        
        x_offset = (width - total_width) // 2
        
        # Render words with AI-detected keywords highlighted
        for word_data in words:
            word = word_data['word'].strip()
            is_keyword = word_data.get('is_keyword', False)
            is_current = word_data.get('highlight', False)
            
            current_font = font_bold if is_keyword else font
            bbox = draw.textbbox((x_offset, y_position), word, font=current_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Highlight keywords with colored background
            if is_keyword:
                padding = 10
                bg_color = self._parse_color(self.config.keyword_highlight_color)
                bg_bbox = [
                    x_offset - padding,
                    y_position - padding,
                    x_offset + text_width + padding,
                    y_position + text_height + padding
                ]
                draw.rounded_rectangle(bg_bbox, radius=8, fill=bg_color)
            
            # Draw outline
            for adj_x in range(-self.outline_width, self.outline_width + 1):
                for adj_y in range(-self.outline_width, self.outline_width + 1):
                    draw.text(
                        (x_offset + adj_x, y_position + adj_y),
                        word,
                        font=current_font,
                        fill=self.outline_color
                    )
            
            # Draw text
            text_color = (0, 0, 0) if is_keyword else self.font_color
            draw.text((x_offset, y_position), word, font=current_font, fill=text_color)
            
            x_offset += text_width + 12
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_bold_hook_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render bold hook subtitles (MrBeast/Hormozi viral style)"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        
        # Check if we're in hook period
        is_hook = any(w.get('is_hook', False) for w in words)
        
        # Use larger font for hooks
        font_size = int(self.font_size * self.config.hook_font_scale) if is_hook else self.font_size
        
        try:
            font_path = self._get_font_path("Arial Bold")
            font = ImageFont.truetype(font_path, font_size)
        except:
            font = ImageFont.load_default()
        
        # Position higher for hooks
        y_position = int(height * 0.35) if is_hook else self._calculate_y_position(height)
        
        # Render text
        for word_data in words:
            word = word_data['word'].strip().upper()  # All caps for hooks
            is_highlight = word_data.get('highlight', False)
            
            bbox = draw.textbbox((0, 0), word, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x_offset = (width - text_width) // 2
            
            # Large background for hooks
            if is_highlight and is_hook:
                padding = 20
                bg_bbox = [
                    x_offset - padding,
                    y_position - padding,
                    x_offset + text_width + padding,
                    y_position + text_height + padding
                ]
                # Bright yellow/gold background
                draw.rounded_rectangle(bg_bbox, radius=15, fill=(255, 215, 0, 220))
            
            # Heavy outline
            outline_width = self.outline_width + 2 if is_hook else self.outline_width
            for adj_x in range(-outline_width, outline_width + 1):
                for adj_y in range(-outline_width, outline_width + 1):
                    draw.text(
                        (x_offset + adj_x, y_position + adj_y),
                        word,
                        font=font,
                        fill=(0, 0, 0)
                    )
            
            # Main text (black for hook, white otherwise)
            text_color = (0, 0, 0) if (is_highlight and is_hook) else (255, 255, 255)
            draw.text((x_offset, y_position), word, font=font, fill=text_color)
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_animated_popup_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render animated pop-up captions"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            font = ImageFont.truetype(font_path, self.font_size)
        except:
            font = ImageFont.load_default()
        
        for word_data in words:
            word = word_data['word'].strip()
            word_start = word_data['start']
            
            # Calculate animation progress (0 to 1)
            time_in_word = current_time - word_start
            animation_progress = min(1.0, time_in_word / self.config.animation_duration)
            
            # Apply animation transform
            scale, alpha = self._get_animation_transform(
                animation_progress,
                self.config.animation_type,
                self.config.animation_intensity
            )
            
            # Scale font size
            animated_font_size = int(self.font_size * scale)
            try:
                animated_font = ImageFont.truetype(font_path, animated_font_size)
            except:
                animated_font = font
            
            bbox = draw.textbbox((0, 0), word, font=animated_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x_offset = (width - text_width) // 2
            
            # Adjust Y for bounce/slide animations
            y_offset = y_position
            if self.config.animation_type == 'slide':
                y_offset = y_position + int((1 - animation_progress) * 50)
            elif self.config.animation_type == 'bounce':
                bounce = abs(math.sin(animation_progress * math.pi))
                y_offset = y_position - int(bounce * 20)
            
            # Draw with alpha
            temp_image = Image.new('RGBA', pil_image.size, (0, 0, 0, 0))
            temp_draw = ImageDraw.Draw(temp_image)
            
            # Outline
            for adj_x in range(-self.outline_width, self.outline_width + 1):
                for adj_y in range(-self.outline_width, self.outline_width + 1):
                    temp_draw.text(
                        (x_offset + adj_x, y_offset + adj_y),
                        word,
                        font=animated_font,
                        fill=(*self.outline_color, int(255 * alpha))
                    )
            
            # Main text
            temp_draw.text(
                (x_offset, y_offset),
                word,
                font=animated_font,
                fill=(*self.font_color, int(255 * alpha))
            )
            
            # Composite
            pil_image = Image.alpha_composite(pil_image.convert('RGBA'), temp_image).convert('RGB')
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_colored_highlight_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render colored highlight subtitles (yellow/green/white keywords)"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            font = ImageFont.truetype(font_path, self.font_size)
        except:
            font = ImageFont.load_default()
        
        # Calculate total width
        total_width = sum(draw.textbbox((0, 0), w['word'], font=font)[2] for w in words) + len(words) * 10
        x_offset = (width - total_width) // 2
        
        # Cycle through highlight colors
        color_index = 0
        
        for word_data in words:
            word = word_data['word'].strip()
            is_current = word_data.get('highlight', False)
            
            bbox = draw.textbbox((x_offset, y_position), word, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Use different highlight colors for important words
            if is_current:
                highlight_color = self._parse_color(
                    self.config.highlight_colors[color_index % len(self.config.highlight_colors)]
                )
                color_index += 1
                
                padding = 10
                bg_bbox = [
                    x_offset - padding,
                    y_position - padding,
                    x_offset + text_width + padding,
                    y_position + text_height + padding
                ]
                draw.rounded_rectangle(bg_bbox, radius=8, fill=highlight_color)
            
            # Outline
            for adj_x in range(-self.outline_width, self.outline_width + 1):
                for adj_y in range(-self.outline_width, self.outline_width + 1):
                    draw.text(
                        (x_offset + adj_x, y_position + adj_y),
                        word,
                        font=font,
                        fill=self.outline_color
                    )
            
            # Text
            text_color = (0, 0, 0) if is_current else self.font_color
            draw.text((x_offset, y_position), word, font=font, fill=text_color)
            
            x_offset += text_width + 10
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_minimal_clean_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render minimal clean captions (premium aesthetic)"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            font = ImageFont.truetype(font_path, self.font_size)
        except:
            font = ImageFont.load_default()
        
        # Combine words into single line
        text = ' '.join(w['word'] for w in words)
        
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        x_offset = (width - text_width) // 2
        
        # Minimal outline (thin)
        outline_width = 2
        for adj_x in range(-outline_width, outline_width + 1):
            for adj_y in range(-outline_width, outline_width + 1):
                draw.text(
                    (x_offset + adj_x, y_position + adj_y),
                    text,
                    font=font,
                    fill=(0, 0, 0)
                )
        
        # Clean white text
        draw.text((x_offset, y_position), text, font=font, fill=(255, 255, 255))
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_beat_sync_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render beat-synced text captions"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            font = ImageFont.truetype(font_path, self.font_size)
        except:
            font = ImageFont.load_default()
        
        for word_data in words:
            word = word_data['word'].strip()
            is_on_beat = word_data.get('beat_sync', False)
            beat_time = word_data.get('beat_time')
            
            # Calculate beat animation
            scale = 1.0
            if is_on_beat and beat_time:
                time_since_beat = current_time - beat_time
                if 0 <= time_since_beat <= 0.2:
                    # Pulse on beat
                    pulse = 1.0 - (time_since_beat / 0.2)
                    scale = 1.0 + (pulse * 0.3 * self.config.animation_intensity)
            
            # Scale font
            beat_font_size = int(self.font_size * scale)
            try:
                beat_font = ImageFont.truetype(font_path, beat_font_size)
            except:
                beat_font = font
            
            bbox = draw.textbbox((0, 0), word, font=beat_font)
            text_width = bbox[2] - bbox[0]
            x_offset = (width - text_width) // 2
            
            # Glow effect on beat
            if is_on_beat and scale > 1.0:
                # Draw glow
                glow_color = self._parse_color(self.config.keyword_highlight_color)
                for i in range(5, 0, -1):
                    alpha = int(100 * (i / 5))
                    for adj_x in range(-i, i + 1):
                        for adj_y in range(-i, i + 1):
                            draw.text(
                                (x_offset + adj_x, y_position + adj_y),
                                word,
                                font=beat_font,
                                fill=(*glow_color, alpha)
                            )
            
            # Outline
            for adj_x in range(-self.outline_width, self.outline_width + 1):
                for adj_y in range(-self.outline_width, self.outline_width + 1):
                    draw.text(
                        (x_offset + adj_x, y_position + adj_y),
                        word,
                        font=beat_font,
                        fill=self.outline_color
                    )
            
            # Main text
            draw.text((x_offset, y_position), word, font=beat_font, fill=self.font_color)
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _render_emphasis_style(
        self,
        frame: np.ndarray,
        words: List[Dict],
        current_time: float
    ) -> np.ndarray:
        """Render emphasis captions (important words bigger/brighter)"""
        pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_image)
        
        height, width = frame.shape[:2]
        y_position = self._calculate_y_position(height)
        
        try:
            font_path = self._get_font_path(self.config.font_family)
            base_font = ImageFont.truetype(font_path, self.font_size)
            emphasis_font = ImageFont.truetype(
                font_path,
                int(self.font_size * self.config.emphasis_scale_factor)
            )
        except:
            base_font = ImageFont.load_default()
            emphasis_font = base_font
        
        # Calculate total width
        total_width = 0
        for word_data in words:
            is_important = word_data.get('is_keyword', False) or word_data.get('highlight', False)
            current_font = emphasis_font if is_important else base_font
            bbox = draw.textbbox((0, 0), word_data['word'], font=current_font)
            total_width += (bbox[2] - bbox[0]) + 12
        
        x_offset = (width - total_width) // 2
        
        for word_data in words:
            word = word_data['word'].strip()
            is_important = word_data.get('is_keyword', False) or word_data.get('highlight', False)
            
            current_font = emphasis_font if is_important else base_font
            bbox = draw.textbbox((x_offset, y_position), word, font=current_font)
            text_width = bbox[2] - bbox[0]
            
            # Adjust Y position for emphasis (center larger text)
            y_offset = y_position
            if is_important:
                y_offset -= int((self.config.emphasis_scale_factor - 1) * self.font_size / 2)
            
            # Outline
            for adj_x in range(-self.outline_width, self.outline_width + 1):
                for adj_y in range(-self.outline_width, self.outline_width + 1):
                    draw.text(
                        (x_offset + adj_x, y_offset + adj_y),
                        word,
                        font=current_font,
                        fill=self.outline_color
                    )
            
            # Text color (emphasis color for important words)
            text_color = self._parse_color(self.config.emphasis_color) if is_important else self.font_color
            draw.text((x_offset, y_offset), word, font=current_font, fill=text_color)
            
            x_offset += text_width + 12
        
        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    
    def _get_animation_transform(
        self,
        progress: float,
        animation_type: str,
        intensity: float
    ) -> tuple:
        """
        Calculate animation transform (scale, alpha) based on progress
        
        Args:
            progress: Animation progress (0 to 1)
            animation_type: Type of animation
            intensity: Animation intensity multiplier
            
        Returns:
            (scale, alpha) tuple
        """
        if animation_type == 'pop':
            # Pop in effect
            if progress < 0.5:
                scale = 0.5 + (progress * 2) * 0.5 * intensity
            else:
                scale = 1.0 + ((1 - progress) * 0.2 * intensity)
            alpha = min(1.0, progress * 2)
        
        elif animation_type == 'zoom':
            # Zoom in effect
            scale = 0.3 + (progress * 0.7 * intensity)
            alpha = progress
        
        elif animation_type == 'fade':
            # Fade in effect
            scale = 1.0
            alpha = progress
        
        elif animation_type == 'bounce':
            # Bounce effect
            bounce = abs(math.sin(progress * math.pi * 2))
            scale = 1.0 + (bounce * 0.15 * intensity)
            alpha = min(1.0, progress * 2)
        
        elif animation_type == 'slide':
            # Slide up effect
            scale = 1.0
            alpha = min(1.0, progress * 1.5)
        
        else:
            scale = 1.0
            alpha = 1.0
        
        return (scale, alpha)
    
    def _add_audio(
        self,
        source_video: str,
        video_without_audio: str,
        output_video: str
    ):
        """Add audio from source video to processed video"""
        import ffmpeg
        
        try:
            input_video = ffmpeg.input(video_without_audio)
            input_audio = ffmpeg.input(source_video)
            
            output = ffmpeg.output(
                input_video,
                input_audio.audio,
                output_video,
                vcodec='copy',
                acodec='aac',
                strict='experimental'
            )
            
            ffmpeg.run(output, overwrite_output=True, quiet=True)
            
        except Exception as e:
            print(f"⚠️ Failed to add audio: {str(e)}")
            # If audio addition fails, just copy the video
            import shutil
            shutil.copy(video_without_audio, output_video)
