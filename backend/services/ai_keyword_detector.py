"""
AI-powered keyword detection service for subtitle highlighting

This service analyzes transcribed text to identify important words and phrases
that should be highlighted in subtitles for maximum engagement.
"""

from typing import List, Dict, Set
import re


class AIKeywordDetector:
    """Detects important keywords in text for subtitle highlighting"""
    
    def __init__(self):
        """Initialize the keyword detector with rule-based NLP"""
        
        # High-importance word categories
        self.action_verbs = {
            'make', 'get', 'create', 'build', 'earn', 'learn', 'discover', 'find',
            'achieve', 'win', 'lose', 'gain', 'save', 'grow', 'increase', 'boost',
            'transform', 'change', 'improve', 'master', 'unlock', 'reveal', 'expose'
        }
        
        self.emotional_words = {
            'amazing', 'incredible', 'shocking', 'unbelievable', 'insane', 'crazy',
            'awesome', 'terrible', 'horrible', 'fantastic', 'perfect', 'worst',
            'best', 'greatest', 'ultimate', 'epic', 'legendary', 'mind-blowing'
        }
        
        self.money_words = {
            'money', 'dollar', 'dollars', 'cash', 'profit', 'revenue', 'income',
            'million', 'billion', 'thousand', 'paid', 'free', 'cost', 'price',
            'expensive', 'cheap', 'rich', 'wealth', 'fortune'
        }
        
        self.question_words = {
            'what', 'why', 'how', 'when', 'where', 'who', 'which'
        }
        
        self.emphasis_words = {
            'never', 'always', 'everyone', 'nobody', 'everything', 'nothing',
            'must', 'need', 'should', 'have to', 'got to', 'only', 'just',
            'exactly', 'literally', 'actually', 'really', 'very', 'extremely'
        }
        
        self.time_words = {
            'now', 'today', 'tomorrow', 'yesterday', 'instantly', 'immediately',
            'quickly', 'fast', 'slow', 'forever', 'never', 'always'
        }
        
        # Combine all high-priority words
        self.high_priority_words = (
            self.action_verbs | self.emotional_words | self.money_words |
            self.question_words | self.emphasis_words | self.time_words
        )
    
    def detect_keywords(
        self,
        words: List[Dict],
        sensitivity: float = 0.7
    ) -> List[Dict]:
        """
        Detect important keywords in a list of words
        
        Args:
            words: List of word dictionaries with 'word', 'start', 'end' keys
            sensitivity: Detection sensitivity (0.1=many keywords, 1.0=few keywords)
            
        Returns:
            List of word dictionaries with added 'importance_score' and 'is_keyword' fields
        """
        enriched_words = []
        
        for i, word_data in enumerate(words):
            word = word_data['word'].strip().lower()
            word_clean = re.sub(r'[^\w\s]', '', word)  # Remove punctuation
            
            # Calculate importance score
            score = self._calculate_importance_score(
                word_clean,
                i,
                len(words),
                words
            )
            
            # Determine if it's a keyword based on sensitivity
            # Higher sensitivity = higher threshold = fewer keywords
            threshold = 0.3 + (sensitivity * 0.4)  # Range: 0.37 to 0.7
            is_keyword = score >= threshold
            
            enriched_words.append({
                **word_data,
                'importance_score': score,
                'is_keyword': is_keyword
            })
        
        return enriched_words
    
    def _calculate_importance_score(
        self,
        word: str,
        position: int,
        total_words: int,
        all_words: List[Dict]
    ) -> float:
        """
        Calculate importance score for a word (0.0 to 1.0)
        
        Factors:
        - Word category (action verb, emotional, money, etc.)
        - Position in sentence (first/last words more important)
        - Capitalization in original text
        - Numbers
        - Word length
        """
        score = 0.0
        
        # Category-based scoring
        if word in self.high_priority_words:
            score += 0.5
        
        if word in self.emotional_words:
            score += 0.2
        
        if word in self.money_words:
            score += 0.2
        
        if word in self.action_verbs:
            score += 0.15
        
        if word in self.question_words:
            score += 0.15
        
        # Position-based scoring (first and last words in segments)
        if position == 0:
            score += 0.1
        elif position == total_words - 1:
            score += 0.1
        
        # Check if word contains numbers
        if re.search(r'\d', word):
            score += 0.3
        
        # Length-based scoring (longer words often more important)
        if len(word) >= 8:
            score += 0.1
        elif len(word) >= 12:
            score += 0.15
        
        # Check if word is capitalized (proper nouns)
        original_word = all_words[position]['word']
        if original_word and original_word[0].isupper() and position > 0:
            score += 0.15
        
        # Check if word is all caps (emphasis)
        if original_word and original_word.isupper() and len(original_word) > 1:
            score += 0.25
        
        # Normalize score to 0-1 range
        return min(1.0, score)
    
    def get_keyword_positions(
        self,
        words: List[Dict],
        sensitivity: float = 0.7
    ) -> List[int]:
        """
        Get positions (indices) of keywords in the word list
        
        Args:
            words: List of word dictionaries
            sensitivity: Detection sensitivity
            
        Returns:
            List of indices where keywords are located
        """
        enriched = self.detect_keywords(words, sensitivity)
        return [i for i, w in enumerate(enriched) if w['is_keyword']]
    
    def analyze_segment_importance(
        self,
        segment_text: str
    ) -> float:
        """
        Analyze overall importance of a text segment
        
        Args:
            segment_text: Text to analyze
            
        Returns:
            Importance score (0.0 to 1.0)
        """
        words = segment_text.lower().split()
        
        if not words:
            return 0.0
        
        # Count high-priority words
        priority_count = sum(1 for w in words if w in self.high_priority_words)
        
        # Calculate ratio
        priority_ratio = priority_count / len(words)
        
        # Boost score if segment contains numbers
        has_numbers = any(re.search(r'\d', w) for w in words)
        if has_numbers:
            priority_ratio += 0.2
        
        # Boost score if segment is a question
        if segment_text.strip().endswith('?'):
            priority_ratio += 0.15
        
        return min(1.0, priority_ratio)
