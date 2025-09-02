"""
Analysis package for City Network Monitor (CNM) Project.

This package contains modules for:
- Sentiment analysis of social media and citizen feedback
- Damage detection in infrastructure images
- Data analysis and insights generation
- Machine learning model management
"""

from .sentiment_analyzer import SentimentAnalyzer
from .damage_detector import DamageDetector

__all__ = [
    'SentimentAnalyzer',
    'DamageDetector'
]
