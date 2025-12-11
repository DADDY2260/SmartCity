"""
Multi-Language NLP for Complaint Processing
===========================================

Supports Hindi, Marathi, and English for:
- Sentiment analysis
- Location extraction
- Problem classification
- Text preprocessing
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
from datetime import datetime, timezone

# Try to import multi-language NLP libraries
try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    from transformers.pipelines import Pipeline as TransformersPipeline
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    TransformersPipeline = object

try:
    from googletrans import Translator
    GOOGLETRANS_AVAILABLE = True
except ImportError:
    GOOGLETRANS_AVAILABLE = False

try:
    import langdetect
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False

logger = logging.getLogger(__name__)

class MultiLanguageNLP:
    """
    Multi-language NLP processor for Hindi, Marathi, and English.
    
    Features:
    - Language detection
    - Multi-language sentiment analysis
    - Location extraction in multiple languages
    - Problem classification in multiple languages
    - Text translation (if needed)
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize multi-language NLP processor.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.models_dir = Path(config.get("models_dir", "models/nlp_models"))
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        self.supported_languages = ['en', 'hi', 'mr']  # English, Hindi, Marathi
        self.models = {}
        self.translator = None
        
        logger.info("MultiLanguageNLP initialized")
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize multi-language NLP models."""
        try:
            # Initialize language detection
            if LANGDETECT_AVAILABLE:
                logger.info("Language detection available")
            else:
                logger.warning("langdetect not available, using fallback")
            
            # Initialize translation (optional, for fallback)
            if GOOGLETRANS_AVAILABLE:
                try:
                    self.translator = Translator()
                    logger.info("Google Translate initialized for fallback translation")
                except Exception as e:
                    logger.warning(f"Could not initialize translator: {e}")
            
            # Initialize Hindi sentiment model
            try:
                # Using a multi-lingual model that supports Hindi
                # ai4bharat/indic-bert or similar
                hindi_model_name = "ai4bharat/indic-bert"
                logger.info(f"Attempting to load Hindi model: {hindi_model_name}")
                # Note: This may require specific model availability
                # For now, we'll use a fallback approach
                self.models['hindi_sentiment'] = None  # Will be loaded on demand
            except Exception as e:
                logger.warning(f"Could not load Hindi model: {e}")
                self.models['hindi_sentiment'] = None
            
            # Initialize English sentiment (using existing transformers)
            if TRANSFORMERS_AVAILABLE:
                try:
                    self.models['english_sentiment'] = pipeline(
                        "sentiment-analysis",
                        model="cardiffnlp/twitter-roberta-base-sentiment-latest"
                    )
                    logger.info("English sentiment model loaded")
                except Exception as e:
                    logger.warning(f"Could not load English sentiment model: {e}")
                    self.models['english_sentiment'] = None
            else:
                self.models['english_sentiment'] = None
            
            # Mumbai-specific location patterns in multiple languages
            self.location_patterns = {
                'en': [
                    r'\b(Bandra|Andheri|Colaba|Worli|Marine Drive|Nariman Point|BKC|Kurla|Santacruz|Vile Parle)\b',
                    r'\b(Mumbai|Bombay)\b',
                    r'\b(West|East|North|South)\b'
                ],
                'hi': [
                    r'\b(बांद्रा|अंधेरी|कोलाबा|वर्ली|मरीन ड्राइव|नरीमन पॉइंट)\b',
                    r'\b(मुंबई|बॉम्बे)\b'
                ],
                'mr': [
                    r'\b(बांद्रा|अंधेरी|कोलाबा|वर्ली|मरीन ड्राइव|नरीमन पॉइंट)\b',
                    r'\b(मुंबई|बॉम्बे)\b'
                ]
            }
            
            logger.info("Multi-language NLP models initialized")
            
        except Exception as e:
            logger.error(f"Error initializing multi-language models: {e}")
    
    def detect_language(self, text: str) -> str:
        """
        Detect language of input text.
        
        Args:
            text: Input text
            
        Returns:
            Language code ('en', 'hi', 'mr', or 'unknown')
        """
        if not text or len(text.strip()) < 3:
            return 'unknown'
        
        try:
            if LANGDETECT_AVAILABLE:
                detected = langdetect.detect(text)
                # Map to our supported languages
                if detected in ['hi', 'mr', 'en']:
                    return detected
                elif detected == 'ne':  # Nepali might be detected for some Hindi
                    return 'hi'
                else:
                    return 'en'  # Default to English
            else:
                # Fallback: simple heuristic
                # Check for Devanagari script (Hindi/Marathi)
                if any('\u0900' <= char <= '\u097F' for char in text):
                    # Could be Hindi or Marathi, default to Hindi for now
                    return 'hi'
                else:
                    return 'en'
        except Exception as e:
            logger.warning(f"Language detection failed: {e}, defaulting to English")
            return 'en'
    
    def analyze_sentiment(self, text: str, language: str = None) -> Dict[str, Any]:
        """
        Analyze sentiment in multiple languages.
        
        Args:
            text: Input text
            language: Language code (auto-detected if None)
            
        Returns:
            Sentiment analysis result
        """
        if language is None:
            language = self.detect_language(text)
        
        try:
            if language == 'en' and self.models.get('english_sentiment'):
                # Use English sentiment model
                result = self.models['english_sentiment'](text)[0]
                return {
                    'sentiment': result['label'].lower(),
                    'confidence': result['score'],
                    'language': 'en'
                }
            elif language in ['hi', 'mr']:
                # For Hindi/Marathi, use multi-lingual model or translation fallback
                if self.translator:
                    try:
                        # Translate to English for sentiment analysis
                        translation_result = self.translator.translate(text, dest='en')
                        # Handle both sync and async versions
                        if hasattr(translation_result, 'text'):
                            translated = translation_result.text
                        elif hasattr(translation_result, '__await__'):
                            # It's a coroutine - skip translation
                            logger.warning("Translation returned coroutine (async), using fallback")
                            raise ValueError("Async translation not supported in sync context")
                        else:
                            # Try to get text directly
                            translated = str(translation_result)
                        
                        if self.models.get('english_sentiment'):
                            result = self.models['english_sentiment'](translated)[0]
                            return {
                                'sentiment': result['label'].lower(),
                                'confidence': result['score'] * 0.9,  # Slightly lower confidence due to translation
                                'language': language,
                                'translated': translated
                            }
                    except (AttributeError, ValueError, Exception) as e:
                        logger.warning(f"Translation failed: {e}")
                
                # Fallback: basic keyword-based sentiment
                return self._basic_sentiment_analysis(text, language)
            else:
                # Unknown language, try English model
                if self.models.get('english_sentiment'):
                    result = self.models['english_sentiment'](text)[0]
                    return {
                        'sentiment': result['label'].lower(),
                        'confidence': result['score'] * 0.7,  # Lower confidence
                        'language': 'unknown'
                    }
                else:
                    return self._basic_sentiment_analysis(text, 'en')
                    
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return {
                'sentiment': 'neutral',
                'confidence': 0.5,
                'language': language or 'unknown',
                'error': str(e)
            }
    
    def _basic_sentiment_analysis(self, text: str, language: str) -> Dict[str, Any]:
        """
        Basic keyword-based sentiment analysis fallback.
        
        Args:
            text: Input text
            language: Language code
            
        Returns:
            Basic sentiment result
        """
        # Negative keywords
        negative_keywords = {
            'en': ['bad', 'poor', 'terrible', 'awful', 'broken', 'damaged', 'problem', 'issue'],
            'hi': ['खराब', 'बुरा', 'टूटा', 'समस्या'],
            'mr': ['खराब', 'वाईट', 'तुटलेले', 'समस्या']
        }
        
        # Positive keywords
        positive_keywords = {
            'en': ['good', 'great', 'excellent', 'nice', 'fixed', 'resolved'],
            'hi': ['अच्छा', 'बढ़िया', 'ठीक'],
            'mr': ['चांगले', 'छान', 'ठीक']
        }
        
        text_lower = text.lower()
        neg_count = sum(1 for word in negative_keywords.get(language, negative_keywords['en']) if word in text_lower)
        pos_count = sum(1 for word in positive_keywords.get(language, positive_keywords['en']) if word in text_lower)
        
        if neg_count > pos_count:
            sentiment = 'negative'
            confidence = min(0.8, 0.5 + (neg_count * 0.1))
        elif pos_count > neg_count:
            sentiment = 'positive'
            confidence = min(0.8, 0.5 + (pos_count * 0.1))
        else:
            sentiment = 'neutral'
            confidence = 0.5
        
        return {
            'sentiment': sentiment,
            'confidence': confidence,
            'language': language
        }
    
    def extract_location(self, text: str, language: str = None) -> List[str]:
        """
        Extract location names from text in multiple languages.
        
        Args:
            text: Input text
            language: Language code (auto-detected if None)
            
        Returns:
            List of extracted location names
        """
        if language is None:
            language = self.detect_language(text)
        
        locations = []
        patterns = self.location_patterns.get(language, self.location_patterns['en'])
        
        import re
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            locations.extend(matches)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_locations = []
        for loc in locations:
            loc_lower = loc.lower()
            if loc_lower not in seen:
                seen.add(loc_lower)
                unique_locations.append(loc)
        
        return unique_locations
    
    def classify_problem(self, text: str, language: str = None) -> Dict[str, Any]:
        """
        Classify problem type from text in multiple languages.
        
        Args:
            text: Input text
            language: Language code (auto-detected if None)
            
        Returns:
            Problem classification result
        """
        if language is None:
            language = self.detect_language(text)
        
        # Problem keywords in multiple languages
        problem_keywords = {
            'pothole': {
                'en': ['pothole', 'hole', 'cavity', 'depression'],
                'hi': ['गड्ढा', 'खड्डा'],
                'mr': ['खड्डा', 'गढ्ढा']
            },
            'crack': {
                'en': ['crack', 'fissure', 'split'],
                'hi': ['दरार', 'टूट'],
                'mr': ['तड', 'फुट']
            },
            'water': {
                'en': ['water', 'leak', 'flooding', 'drainage'],
                'hi': ['पानी', 'रिसाव', 'जल निकासी'],
                'mr': ['पाणी', 'गळती', 'जलनिकास']
            },
            'traffic': {
                'en': ['traffic', 'congestion', 'jam'],
                'hi': ['ट्रैफिक', 'भीड़', 'जाम'],
                'mr': ['रहदारी', 'गर्दी', 'जाम']
            }
        }
        
        text_lower = text.lower()
        problem_scores = {}
        
        for problem_type, keywords in problem_keywords.items():
            lang_keywords = keywords.get(language, keywords['en'])
            score = sum(1 for keyword in lang_keywords if keyword in text_lower)
            if score > 0:
                problem_scores[problem_type] = score
        
        if problem_scores:
            predicted_problem = max(problem_scores, key=problem_scores.get)
            confidence = min(0.9, 0.5 + (problem_scores[predicted_problem] * 0.1))
        else:
            predicted_problem = 'other'
            confidence = 0.3
        
        return {
            'problem_type': predicted_problem,
            'confidence': confidence,
            'language': language,
            'all_scores': problem_scores
        }

