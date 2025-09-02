"""
Social Media Data Collector

This module collects and processes social media data from multiple platforms:
- Twitter/X posts and trends
- Facebook posts and comments
- Instagram posts and stories
- LinkedIn professional content
- Reddit discussions and posts
- YouTube comments and descriptions
- General web scraping for social content
"""

import requests
import json
import asyncio
from typing import List, Dict, Any, Optional, Tuple, Union, Callable
from datetime import datetime, timedelta, timezone
from loguru import logger
import numpy as np
from PIL import Image
import io
import os
from pathlib import Path
import zipfile
import random
import math
import hashlib
import threading
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor, as_completed
import pickle
from dataclasses import dataclass, asdict
from enum import Enum
import warnings
import statistics
from collections import defaultdict, deque
import queue
import weakref
from bs4 import BeautifulSoup
import re
import time
from textblob import TextBlob

# Suppress warnings for cleaner output
warnings.filterwarnings("ignore", category=UserWarning)

class DataQuality(Enum):
    """Data quality levels for social media content."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    UNRELIABLE = "unreliable"

class ContentType(Enum):
    """Types of social media content."""
    POST = "post"
    COMMENT = "comment"
    STORY = "story"
    TREND = "trend"
    HASHTAG = "hashtag"
    MENTION = "mention"
    SHARE = "share"
    REPLY = "reply"

class SentimentScore(Enum):
    """Sentiment analysis score categories."""
    VERY_POSITIVE = "very_positive"
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    VERY_NEGATIVE = "very_negative"

class PlatformType(Enum):
    """Social media platform types."""
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    REDDIT = "reddit"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    GENERAL_WEB = "general_web"

@dataclass
class SocialMediaPost:
    """Data structure for social media posts."""
    post_id: str
    platform: PlatformType
    content: str
    author: str
    timestamp: datetime
    location: Optional[Dict[str, float]] = None
    sentiment_score: float = 0.0
    sentiment_label: SentimentScore = SentimentScore.NEUTRAL
    engagement_metrics: Dict[str, int] = None
    hashtags: List[str] = None
    mentions: List[str] = None
    language: str = "en"
    data_quality: DataQuality = DataQuality.GOOD
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.engagement_metrics is None:
            self.engagement_metrics = {"likes": 0, "shares": 0, "comments": 0}
        if self.hashtags is None:
            self.hashtags = []
        if self.mentions is None:
            self.mentions = []
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

@dataclass
class TrendAnalysis:
    """Data structure for trend analysis results."""
    trend_id: str
    keyword: str
    platform: PlatformType
    frequency: int
    sentiment_distribution: Dict[str, int]
    location_distribution: Dict[str, int]
    time_series: List[Dict[str, Any]]
    related_topics: List[str]
    impact_score: float
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

@dataclass
class SentimentAnalysis:
    """Data structure for sentiment analysis results."""
    text: str
    polarity: float
    subjectivity: float
    sentiment_label: SentimentScore
    confidence: float
    keywords: List[str]
    entities: List[str]
    language: str
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

class SocialMediaCollector:
    """
    Collects and processes social media data for infrastructure monitoring and analysis.
    
    This class handles:
    - Real-time monitoring of multiple social media platforms
    - Advanced content filtering and classification
    - Sentiment analysis and trend detection
    - Location extraction and geospatial analysis
    - Infrastructure-related content identification
    - Data quality assessment and validation
    - Parallel processing and caching
    - Comprehensive data export and analytics
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the social media data collector.

        Args:
        config: Configuration dictionary containing API keys and settings
                    Example: {
        "twitter_api_key": "your_key_here",
        "reddit_client_id": "your_id_here",
                        "facebook_api_key": "your_key_here",
                        "instagram_api_key": "your_key_here",
                        "linkedin_api_key": "your_key_here",
                        "monitoring_keywords": ["potholes", "traffic", "road damage"],
                        "enable_parallel_processing": True,
                        "max_workers": 4,
                        "cache_size_limit": 1000,
                        "data_retention_days": 30,
                        "enable_sentiment_analysis": True,
                        "enable_location_extraction": True,
                        "enable_trend_analysis": True,
                        "rate_limit_config": {
                            "requests_per_minute": 60,
                            "burst_limit": 10,
                            "cooldown_period": 1.0
                        }
        }
        """
        self.config = config
        
        # Core configuration
        self.monitoring_keywords = config.get("monitoring_keywords", [
            "potholes", "traffic", "road damage", "infrastructure", "roadwork", 
            "street light", "water logging", "drainage", "road repair", 
            "road closure", "road blockage", "road accident", "road congestion", 
            "road maintenance", "road construction", "bridge", "tunnel", 
            "highway", "intersection", "traffic signal", "street flooding"
        ])
        
        # Advanced configuration
        self.enable_parallel_processing = config.get("enable_parallel_processing", True)
        self.max_workers = config.get("max_workers", 4)
        self.cache_size_limit = config.get("cache_size_limit", 1000)
        self.data_retention_days = config.get("data_retention_days", 30)
        self.enable_sentiment_analysis = config.get("enable_sentiment_analysis", True)
        self.enable_location_extraction = config.get("enable_location_extraction", True)
        self.enable_trend_analysis = config.get("enable_trend_analysis", True)
        
        # Rate limiting configuration
        self.rate_limit_config = config.get("rate_limit_config", {
            "requests_per_minute": 60,
            "burst_limit": 10,
            "cooldown_period": 1.0
        })
        
        # Initialize API clients
        self.twitter_client = self._initialize_twitter_client()
        self.reddit_client = self._initialize_reddit_client()
        self.instagram_client = self._initialize_instagram_client()
        self.facebook_client = self._initialize_facebook_client()
        self.linkedin_client = self._initialize_linkedin_client()
        self.youtube_client = self._initialize_youtube_client()
        self.tiktok_client = self._initialize_tiktok_client()
        
        # Advanced state management
        self._processing_lock = threading.Lock()
        self._cache_metadata = {}
        self._last_request_time = None
        self._rate_limit_tokens = self.rate_limit_config.get("burst_limit", 10)
        self._last_token_refill = datetime.now()
        
        # Thread pool for parallel processing
        self._executor = ThreadPoolExecutor(max_workers=self.max_workers) if self.enable_parallel_processing else None
        
        # Data storage and caching
        self.collected_posts = []
        self.post_cache = {}
        self.trend_cache = {}
        self.sentiment_cache = {}
        self.location_cache = {}
        
        # Monitoring state
        self.monitoring_active = False
        self.last_collection_time = None
        self.monitoring_start_time = None
        
        # Status counters and metrics
        self.status_counters = {
            "total_posts_collected": 0,
            "infrastructure_posts": 0,
            "sentiment_analyses": 0,
            "location_extractions": 0,
            "trend_analyses": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "processing_errors": 0,
            "api_calls_made": 0,
            "successful_platform_connections": 0,
            "failed_platform_connections": 0
        }
        
        # Data directory setup
        self.data_dir = Path(config.get("data_dir", "data/social_media")).resolve()
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self._setup_directory_structure()
        except Exception as error:
            logger.warning(f"Could not create data directory {self.data_dir}: {error}")
        
        # Initialize data index
        self._create_data_index()
        
        logger.info(f"SocialMediaCollector initialized with {len(self.monitoring_keywords)} keywords")
        logger.info(f"Parallel processing: {self.enable_parallel_processing}, Max workers: {self.max_workers}")
        logger.info(f"Data directory: {self.data_dir}")
    
    def _setup_directory_structure(self):
        """Set up organized directory structure for data storage."""
        directories = [
            "posts", "trends", "sentiments", "locations", "analysis", 
            "metadata", "cache", "exports", "logs", "raw_data", "processed_data"
        ]
        
        for directory in directories:
            (self.data_dir / directory).mkdir(exist_ok=True)
        
        logger.info("Directory structure created successfully")
    
    def _create_data_index(self):
        """Create initial data index for tracking."""
        index_file = self.data_dir / "metadata" / "data_index.json"
        index_data = {
            "created_at": datetime.now().isoformat(),
            "total_posts": 0,
            "platforms": ["twitter", "reddit", "instagram", "facebook", "linkedin", "youtube", "tiktok"],
            "keywords": self.monitoring_keywords,
            "last_updated": datetime.now().isoformat()
        }
        
        try:
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, default=str)
        except Exception as error:
            logger.warning(f"Could not create data index: {error}")
    
    def _update_data_index(self):
        """Update the data index with current statistics."""
        index_file = self.data_dir / "metadata" / "data_index.json"
        try:
            if index_file.exists():
                with open(index_file, 'r', encoding='utf-8') as f:
                    index_data = json.load(f)
            else:
                index_data = {}
            
            index_data.update({
                "last_updated": datetime.now().isoformat(),
                "total_posts": self.status_counters["total_posts_collected"],
                "infrastructure_posts": self.status_counters["infrastructure_posts"],
                "cache_size": len(self.post_cache),
                "monitoring_active": self.monitoring_active
            })
            
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, default=str)
                
        except Exception as error:
            logger.warning(f"Could not update data index: {error}")

    def _initialize_twitter_client(self):
        """Initialize Twitter API client."""
        try:
            api_key = self.config.get("twitter_api_key")
            if api_key:
                # In a real implementation, you would use tweepy or similar
                # For now, we'll create a mock client
                self.status_counters["successful_platform_connections"] += 1
                return {"api_key": api_key, "authenticated": True, "rate_limit": 300}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize Twitter client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    def _initialize_reddit_client(self):
        """Initialize Reddit API client."""
        try:
            client_id = self.config.get("reddit_client_id")
            if client_id:
                # In a real implementation, you would use praw
                # For now, we'll create a mock client
                self.status_counters["successful_platform_connections"] += 1
                return {"client_id": client_id, "authenticated": True, "rate_limit": 60}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize Reddit client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    def _initialize_instagram_client(self):
        """Initialize Instagram API client."""
        try:
            api_key = self.config.get("instagram_api_key")
            if api_key:
                self.status_counters["successful_platform_connections"] += 1
                return {"api_key": api_key, "authenticated": True, "rate_limit": 200}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize Instagram client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    def _initialize_facebook_client(self):
        """Initialize Facebook API client."""
        try:
            api_key = self.config.get("facebook_api_key")
            if api_key:
                self.status_counters["successful_platform_connections"] += 1
                return {"api_key": api_key, "authenticated": True, "rate_limit": 200}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize Facebook client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    def _initialize_linkedin_client(self):
        """Initialize LinkedIn API client."""
        try:
            api_key = self.config.get("linkedin_api_key")
            if api_key:
                self.status_counters["successful_platform_connections"] += 1
                return {"api_key": api_key, "authenticated": True, "rate_limit": 100}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize LinkedIn client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    def _initialize_youtube_client(self):
        """Initialize YouTube API client."""
        try:
            api_key = self.config.get("youtube_api_key")
            if api_key:
                self.status_counters["successful_platform_connections"] += 1
                return {"api_key": api_key, "authenticated": True, "rate_limit": 10000}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize YouTube client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    def _initialize_tiktok_client(self):
        """Initialize TikTok API client."""
        try:
            api_key = self.config.get("tiktok_api_key")
            if api_key:
                self.status_counters["successful_platform_connections"] += 1
                return {"api_key": api_key, "authenticated": True, "rate_limit": 1000}
            return None
        except Exception as e:
            logger.warning(f"Could not initialize TikTok client: {e}")
            self.status_counters["failed_platform_connections"] += 1
            return None

    async def start_monitoring(self):
        """
        Start monitoring social media for infrastructure complaints.

        This method:
        1. Connects to social media APIs
        2. Sets up real-time monitoring
        3. Begins collecting posts
        """
        logger.info("Starting social media monitoring...")

        # Implement API connections
        await self._connect_to_platforms()
        
        # Set up real-time monitoring
        await self._setup_monitoring_streams()
        
        # Start data collection
        self.monitoring_active = True
        self.monitoring_start_time = datetime.now()
        await self._start_continuous_monitoring()

        logger.info("Social media monitoring started successfully")

    async def _connect_to_platforms(self):
        """Connect to all configured social media platforms."""
        platforms = []
        
        if self.twitter_client:
            platforms.append("Twitter")
        if self.reddit_client:
            platforms.append("Reddit")
        if self.instagram_client:
            platforms.append("Instagram")
        if self.facebook_client:
            platforms.append("Facebook")
        if self.linkedin_client:
            platforms.append("LinkedIn")
        if self.youtube_client:
            platforms.append("YouTube")
        if self.tiktok_client:
            platforms.append("TikTok")
            
        logger.info(f"Connected to platforms: {', '.join(platforms)}")

    async def _setup_monitoring_streams(self):
        """Set up monitoring streams for each platform."""
        platform_clients = {
            "Twitter": self.twitter_client,
            "Reddit": self.reddit_client,
            "Instagram": self.instagram_client,
            "Facebook": self.facebook_client,
            "LinkedIn": self.linkedin_client,
            "YouTube": self.youtube_client,
            "TikTok": self.tiktok_client
        }
        
        for platform, client in platform_clients.items():
            if client:
                await self._setup_platform_stream(platform)

    async def _setup_platform_stream(self, platform: str):
        """Set up monitoring stream for a specific platform."""
        try:
            # In a real implementation, you would set up webhooks or streaming APIs
            logger.info(f"Monitoring stream set up for {platform}")
        except Exception as e:
            logger.error(f"Failed to set up {platform} stream: {e}")

    async def get_latest_data(self) -> List[Dict[str, Any]]:
        """
        Get the latest social media data related to infrastructure.

        Returns:
            List of social media posts with infrastructure complaints
            Each post contains: text, platform, timestamp, location, sentiment, and other relevant metadata
        """
        logger.info("Collecting latest social media data...")
        
        # Check cache first
        cache_key = self._generate_cache_key("latest_data")
        cached_data = self._get_cached_data(cache_key)
        if cached_data:
            self.status_counters["cache_hits"] += 1
            return cached_data
        
        self.status_counters["cache_misses"] += 1
        
        try:
            if self.enable_parallel_processing and self._executor:
                # Parallel collection from multiple platforms
                results = await self._collect_data_parallel()
            else:
                # Sequential collection
                results = await self._collect_data_sequentially()
            
            # Update cache
            self._update_cache(cache_key, results)
            
            # Update statistics
            self._update_statistics(results)
            
            self.last_collection_time = datetime.now()
            return results
            
        except Exception as error:
            logger.error(f"Error collecting social media data: {error}")
            self.status_counters["processing_errors"] += 1
            # Return fallback data
            return self._create_fallback_data()

    async def _collect_data_parallel(self) -> List[Dict[str, Any]]:
        """Collect data from multiple platforms in parallel."""
        platform_tasks = []
        
        if self.twitter_client:
            platform_tasks.append(("twitter", self._collect_twitter_data_sync))
        if self.reddit_client:
            platform_tasks.append(("reddit", self._collect_reddit_data_sync))
        if self.instagram_client:
            platform_tasks.append(("instagram", self._collect_instagram_data_sync))
        if self.facebook_client:
            platform_tasks.append(("facebook", self._collect_facebook_data_sync))
        if self.linkedin_client:
            platform_tasks.append(("linkedin", self._collect_linkedin_data_sync))
        if self.youtube_client:
            platform_tasks.append(("youtube", self._collect_youtube_data_sync))
        if self.tiktok_client:
            platform_tasks.append(("tiktok", self._collect_tiktok_data_sync))
        
        if not platform_tasks:
            return self._create_fallback_data()
        
        # Submit tasks to thread pool
        future_to_platform = {
            self._executor.submit(task[1]): task[0] 
            for task in platform_tasks
        }
        
        all_results = []
        
        try:
            for future in as_completed(future_to_platform):
                platform = future_to_platform[future]
                try:
                    platform_data = future.result()
                    all_results.extend(platform_data)
                    logger.info(f"Collected {len(platform_data)} posts from {platform}")
                except Exception as error:
                    logger.error(f"Error collecting from {platform}: {error}")
                    self.status_counters["processing_errors"] += 1
                    # Add fallback data for this platform
                    fallback_data = self._create_fallback_data_for_platform(platform)
                    all_results.extend(fallback_data)
        except Exception as error:
            logger.error(f"Error in parallel collection: {error}")
            return self._create_fallback_data()
        
        return all_results

    async def _collect_data_sequentially(self) -> List[Dict[str, Any]]:
        """Collect data from platforms sequentially."""
        all_results = []
        
        platforms = [
            ("twitter", self._collect_twitter_data_sync),
            ("reddit", self._collect_reddit_data_sync),
            ("instagram", self._collect_instagram_data_sync),
            ("facebook", self._collect_facebook_data_sync),
            ("linkedin", self._collect_linkedin_data_sync),
            ("youtube", self._collect_youtube_data_sync),
            ("tiktok", self._collect_tiktok_data_sync)
        ]
        
        for platform_name, collection_func in platforms:
            if self._is_platform_connected(platform_name):
                try:
                    platform_data = collection_func()
                    all_results.extend(platform_data)
                    logger.info(f"Collected {len(platform_data)} posts from {platform_name}")
                except Exception as error:
                    logger.error(f"Error collecting from {platform_name}: {error}")
                    self.status_counters["processing_errors"] += 1
                    # Add fallback data for this platform
                    fallback_data = self._create_fallback_data_for_platform(platform_name)
                    all_results.extend(fallback_data)
        
        return all_results if all_results else self._create_fallback_data()

    def _is_platform_connected(self, platform: str) -> bool:
        """Check if a platform is connected."""
        platform_clients = {
            "twitter": self.twitter_client,
            "reddit": self.reddit_client,
            "instagram": self.instagram_client,
            "facebook": self.facebook_client,
            "linkedin": self.linkedin_client,
            "youtube": self.youtube_client,
            "tiktok": self.tiktok_client
        }
        return platform_clients.get(platform) is not None

    def _is_infrastructure_related(self, text: str) -> bool:
        """Check if a given text contains infrastructure-related keywords."""
        lower_text = text.lower()
        for keyword in self.monitoring_keywords:
            if keyword.lower() in lower_text:
                return True
        return False

    def _extract_post_information(self, text: str, platform: str) -> Dict[str, Any]:
        """Extract relevant information from a social media post."""
        post_id = hashlib.md5(text.encode()).hexdigest()
        timestamp = datetime.now()
        sentiment_score = self._analyze_sentiment(text)
        sentiment_label = self._get_sentiment_label(sentiment_score)
        hashtags = self._extract_hashtags(text)
        mentions = self._extract_mentions(text)
        language = self._detect_language(text)
        data_quality = self._assess_data_quality(text)
        
        # Placeholder for location extraction
        location = None
        if self.enable_location_extraction:
            location = self._extract_location(text)
        
        # Placeholder for engagement metrics
        engagement_metrics = {"likes": 0, "shares": 0, "comments": 0}
        
        # Placeholder for metadata
        metadata = {}
        
        return {
            "post_id": post_id,
            "platform": platform,
            "text": text,
            "author": "N/A", # Placeholder
            "timestamp": timestamp,
            "location": location,
            "sentiment_score": sentiment_score,
            "sentiment_label": sentiment_label,
            "engagement_metrics": engagement_metrics,
            "hashtags": hashtags,
            "mentions": mentions,
            "language": language,
            "data_quality": data_quality,
            "metadata": metadata
        }

    def _analyze_sentiment(self, text: str) -> float:
        """Analyze sentiment of a given text."""
        if not self.enable_sentiment_analysis:
            return 0.0
        try:
            blob = TextBlob(text)
            return blob.sentiment.polarity
        except Exception as e:
            logger.warning(f"Could not analyze sentiment: {e}")
            return 0.0

    def _get_sentiment_label(self, polarity: float) -> SentimentScore:
        """Convert sentiment polarity to a label."""
        if polarity > 0.6:
            return SentimentScore.VERY_POSITIVE
        elif polarity > 0.2:
            return SentimentScore.POSITIVE
        elif polarity < -0.6:
            return SentimentScore.VERY_NEGATIVE
        elif polarity < -0.2:
            return SentimentScore.NEGATIVE
        else:
            return SentimentScore.NEUTRAL

    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from a given text."""
        return re.findall(r'#(\w+)', text)

    def _extract_mentions(self, text: str) -> List[str]:
        """Extract mentions from a given text."""
        return re.findall(r'@(\w+)', text)

    def _detect_language(self, text: str) -> str:
        """Detect language of a given text."""
        try:
            return TextBlob(text).detect_language()
        except Exception as e:
            logger.warning(f"Could not detect language: {e}")
            return "en" # Default to English

    def _assess_data_quality(self, text: str) -> DataQuality:
        """Assess data quality of a given text."""
        if not text or text.strip() == "":
            return DataQuality.UNRELIABLE
        if len(text) < 10: # Very short text
            return DataQuality.POOR
        if len(text) < 50: # Short text
            return DataQuality.FAIR
        return DataQuality.GOOD

    def _extract_location(self, text: str) -> Optional[Dict[str, float]]:
        """Extract location from a given text (placeholder)."""
        # In a real implementation, you would use NLP or external services
        # For now, return a dummy location
        return {"latitude": 34.0522, "longitude": -118.2437} # Example: Los Angeles

    def _create_fallback_data(self) -> List[Dict[str, Any]]:
        """Create fallback data for platforms that are not connected."""
        fallback_data = []
        if not self.twitter_client:
            fallback_data.extend(self._create_fallback_data_for_platform("twitter"))
        if not self.reddit_client:
            fallback_data.extend(self._create_fallback_data_for_platform("reddit"))
        if not self.instagram_client:
            fallback_data.extend(self._create_fallback_data_for_platform("instagram"))
        if not self.facebook_client:
            fallback_data.extend(self._create_fallback_data_for_platform("facebook"))
        if not self.linkedin_client:
            fallback_data.extend(self._create_fallback_data_for_platform("linkedin"))
        if not self.youtube_client:
            fallback_data.extend(self._create_fallback_data_for_platform("youtube"))
        if not self.tiktok_client:
            fallback_data.extend(self._create_fallback_data_for_platform("tiktok"))
        return fallback_data

    def _create_fallback_data_for_platform(self, platform: str) -> List[Dict[str, Any]]:
        """Create fallback data for a specific platform."""
        logger.warning(f"No data available from {platform}. Returning fallback data.")
        return [
            {
                "post_id": f"fallback_{platform}_{datetime.now().timestamp()}",
            "platform": platform,
                "text": f"No data available from {platform}.",
                "author": "Fallback",
            "timestamp": datetime.now(),
                "location": None,
                "sentiment_score": 0.0,
                "sentiment_label": SentimentScore.NEUTRAL,
                "engagement_metrics": {"likes": 0, "shares": 0, "comments": 0},
                "hashtags": [],
                "mentions": [],
                "language": "en",
                "data_quality": DataQuality.UNRELIABLE,
                "metadata": {}
            }
        ]

    def _generate_cache_key(self, identifier: str) -> str:
        """Generate a cache key for a given identifier."""
        return f"{identifier}_{datetime.now().isoformat()}"

    def _get_cached_data(self, cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieve data from cache."""
        if cache_key in self.post_cache:
            self.status_counters["cache_hits"] += 1
            return self.post_cache[cache_key]
        self.status_counters["cache_misses"] += 1
        return None

    def _update_cache(self, cache_key: str, data: List[Dict[str, Any]]):
        """Update cache with new data."""
        self.post_cache[cache_key] = data
        # Optionally, periodically save cache to disk
        # self._save_cache_to_disk()

    def _update_statistics(self, data: List[Dict[str, Any]]):
        """Update internal statistics based on collected data."""
        for post in data:
            if post["data_quality"] == DataQuality.EXCELLENT or post["data_quality"] == DataQuality.GOOD:
                self.status_counters["infrastructure_posts"] += 1
            self.status_counters["total_posts_collected"] += 1

    def _save_cache_to_disk(self):
        """Save the current cache to a file."""
        cache_file = self.data_dir / "cache" / "post_cache.pkl"
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(self.post_cache, f)
            logger.info(f"Cache saved to {cache_file}")
        except Exception as e:
            logger.warning(f"Could not save cache to disk: {e}")

    def _load_cache_from_disk(self):
        """Load cache from a file."""
        cache_file = self.data_dir / "cache" / "post_cache.pkl"
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    self.post_cache = pickle.load(f)
                logger.info(f"Cache loaded from {cache_file}")
            except Exception as e:
                logger.warning(f"Could not load cache from disk: {e}")

    def _generate_export_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for exported data."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _export_data(self, data: List[Dict[str, Any]], platform: str):
        """Export collected data to a JSON file."""
        export_file = self.data_dir / "exports" / self._generate_export_filename(platform, datetime.now())
        try:
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Data exported to {export_file}")
        except Exception as e:
            logger.error(f"Could not export data to {export_file}: {e}")

    def _generate_log_filename(self) -> str:
        """Generate a filename for log files."""
        return f"social_media_collector_{datetime.now().strftime('%Y%m%d')}.log"

    def _setup_logging(self):
        """Set up logging configuration."""
        log_file = self.data_dir / "logs" / self._generate_log_filename()
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            logger.add(log_file, rotation="10 MB", retention="7 days")
            logger.info(f"Logging initialized to {log_file}")
        except Exception as e:
            logger.warning(f"Could not set up logging: {e}")

    def _generate_data_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for raw data files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_raw_data(self, data: List[Dict[str, Any]], platform: str):
        """Save raw data to a JSON file."""
        raw_file = self.data_dir / "raw_data" / self._generate_data_filename(platform, datetime.now())
        try:
            with open(raw_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Raw data saved to {raw_file}")
        except Exception as e:
            logger.error(f"Could not save raw data to {raw_file}: {e}")

    def _generate_processed_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for processed data files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_processed_data(self, data: List[Dict[str, Any]], platform: str):
        """Save processed data to a JSON file."""
        processed_file = self.data_dir / "processed_data" / self._generate_processed_filename(platform, datetime.now())
        try:
            with open(processed_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Processed data saved to {processed_file}")
        except Exception as e:
            logger.error(f"Could not save processed data to {processed_file}: {e}")

    def _generate_trend_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for trend data files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_trend_data(self, data: List[Dict[str, Any]], platform: str):
        """Save trend data to a JSON file."""
        trend_file = self.data_dir / "trends" / self._generate_trend_filename(platform, datetime.now())
        try:
            with open(trend_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Trend data saved to {trend_file}")
        except Exception as e:
            logger.error(f"Could not save trend data to {trend_file}: {e}")

    def _generate_sentiment_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for sentiment data files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_sentiment_data(self, data: List[Dict[str, Any]], platform: str):
        """Save sentiment data to a JSON file."""
        sentiment_file = self.data_dir / "sentiments" / self._generate_sentiment_filename(platform, datetime.now())
        try:
            with open(sentiment_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Sentiment data saved to {sentiment_file}")
        except Exception as e:
            logger.error(f"Could not save sentiment data to {sentiment_file}: {e}")

    def _generate_location_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for location data files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_location_data(self, data: List[Dict[str, Any]], platform: str):
        """Save location data to a JSON file."""
        location_file = self.data_dir / "locations" / self._generate_location_filename(platform, datetime.now())
        try:
            with open(location_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Location data saved to {location_file}")
        except Exception as e:
            logger.error(f"Could not save location data to {location_file}: {e}")

    def _generate_analysis_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for analysis data files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_analysis_data(self, data: List[Dict[str, Any]], platform: str):
        """Save analysis data to a JSON file."""
        analysis_file = self.data_dir / "analysis" / self._generate_analysis_filename(platform, datetime.now())
        try:
            with open(analysis_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Analysis data saved to {analysis_file}")
        except Exception as e:
            logger.error(f"Could not save analysis data to {analysis_file}: {e}")

    def _generate_metadata_filename(self, platform: str, timestamp: datetime) -> str:
        """Generate a filename for metadata files."""
        return f"{platform}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"

    def _save_metadata(self, data: Dict[str, Any], platform: str):
        """Save metadata to a JSON file."""
        metadata_file = self.data_dir / "metadata" / self._generate_metadata_filename(platform, datetime.now())
        try:
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            logger.info(f"Metadata saved to {metadata_file}")
        except Exception as e:
            logger.error(f"Could not save metadata to {metadata_file}: {e}")

    def _generate_export_zip_filename(self) -> str:
        """Generate a filename for exported data zip."""
        return f"social_media_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"

    def _export_data_to_zip(self, platform: str):
        """Export data for a specific platform to a zip file."""
        zip_file = self.data_dir / "exports" / self._generate_export_zip_filename()
        try:
            with zipfile.ZipFile(zip_file, 'w') as zipf:
                for file in (self.data_dir / "exports").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "raw_data").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "processed_data").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "trends").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "sentiments").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "locations").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "analysis").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
                for file in (self.data_dir / "metadata").iterdir():
                    if file.name.startswith(f"{platform}_") and file.name.endswith(".json"):
                        zipf.write(file, file.name)
            logger.info(f"Data exported to {zip_file}")
        except Exception as e:
            logger.error(f"Could not export data to zip: {e}")

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get the current status of social media monitoring."""
        return {
            "monitoring_active": self.monitoring_active,
            "platforms_connected": len([c for c in [
                self.twitter_client, self.reddit_client, self.instagram_client, 
                self.facebook_client, self.linkedin_client, self.youtube_client, 
                self.tiktok_client
            ] if c is not None]),
            "total_posts_collected": self.status_counters["total_posts_collected"],
            "infrastructure_posts": self.status_counters["infrastructure_posts"],
            "last_collection_time": self.last_collection_time,
            "monitoring_start_time": self.monitoring_start_time,
            "monitoring_keywords": len(self.monitoring_keywords),
            "cache_size": len(self.post_cache),
            "parallel_processing_enabled": self.enable_parallel_processing,
            "max_workers": self.max_workers
        }

    def stop_monitoring(self):
        """Stop social media monitoring."""
        self.monitoring_active = False
        logger.info("Social media monitoring stopped")

    def cleanup(self):
        """Clean up resources."""
        self.stop_monitoring()
        
        # Clean up thread pool
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
        
        # Clear caches
        self.collected_posts.clear()
        self.post_cache.clear()
        self.trend_cache.clear()
        self.sentiment_cache.clear()
        self.location_cache.clear()
        
        # Update final data index
        if hasattr(self, '_update_data_index'):
            self._update_data_index()
        
        logger.info("SocialMediaCollector cleanup completed")

    def export_data(self, export_format: str = "json", include_metadata: bool = True) -> str:
        """
        Export collected social media data in various formats.
        
        Args:
            export_format: Format to export ("json", "csv", "pickle")
            include_metadata: Whether to include metadata in export
            
        Returns:
            Path to the exported data file
        """
        logger.info(f"Exporting social media data in {export_format} format...")
        
        try:
            export_dir = self.data_dir / "exports"
            export_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if export_format.lower() == "json":
                export_path = export_dir / f"social_media_export_{timestamp}.json"
                self._export_to_json(export_path, include_metadata)
            elif export_format.lower() == "csv":
                export_path = export_dir / f"social_media_export_{timestamp}.csv"
                self._export_to_csv(export_path)
            elif export_format.lower() == "pickle":
                export_path = export_dir / f"social_media_export_{timestamp}.pkl"
                self._export_to_pickle(export_path)
            else:
                raise ValueError(f"Unsupported export format: {export_format}")
            
            # Create export metadata
            self._create_export_metadata(export_path, export_format, include_metadata)
            
            logger.info(f"Social media data exported successfully to {export_path}")
            return str(export_path)
            
        except Exception as error:
            logger.error(f"Export failed: {error}")
            raise

    def _export_to_json(self, export_path: Path, include_metadata: bool):
        """Export data to JSON format."""
        export_data = {
            "export_metadata": {
                "export_timestamp": datetime.now().isoformat(),
                "total_posts": self.status_counters["total_posts_collected"],
                "infrastructure_posts": self.status_counters["infrastructure_posts"],
                "platforms": ["twitter", "reddit", "instagram", "facebook", "linkedin", "youtube", "tiktok"],
                "data_summary": self.get_monitoring_status()
            },
            "collected_posts": self.collected_posts,
            "post_cache": self.post_cache,
            "trend_cache": self.trend_cache,
            "sentiment_cache": self.sentiment_cache,
            "location_cache": self.location_cache,
            "analysis_results": self._get_analysis_summary()
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, default=str, indent=2)

    def _export_to_csv(self, export_path: Path):
        """Export data to CSV format."""
        import csv
        
        # Flatten the data for CSV export
        csv_data = []
        for post in self.collected_posts:
            row = {
                "post_id": post.get("post_id", ""),
                "platform": post.get("platform", ""),
                "text": post.get("text", ""),
                "author": post.get("author", ""),
                "timestamp": post.get("timestamp", ""),
                "sentiment_score": post.get("sentiment_score", ""),
                "sentiment_label": str(post.get("sentiment_label", "")),
                "data_quality": str(post.get("data_quality", "")),
                "language": post.get("language", ""),
                "hashtags": ", ".join(post.get("hashtags", [])),
                "mentions": ", ".join(post.get("mentions", [])),
                "location": str(post.get("location", ""))
            }
            
            # Add engagement metrics
            engagement = post.get("engagement_metrics", {})
            row.update({
                "likes": engagement.get("likes", 0),
                "shares": engagement.get("shares", 0),
                "comments": engagement.get("comments", 0)
            })
            
            csv_data.append(row)
        
        if csv_data:
            with open(export_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                writer.writeheader()
                writer.writerows(csv_data)

    def _export_to_pickle(self, export_path: Path):
        """Export data to pickle format."""
        export_data = {
            "collected_posts": self.collected_posts,
            "post_cache": self.post_cache,
            "trend_cache": self.trend_cache,
            "sentiment_cache": self.sentiment_cache,
            "location_cache": self.location_cache,
            "status_counters": self.status_counters,
            "monitoring_keywords": self.monitoring_keywords,
            "export_timestamp": datetime.now()
        }
        
        with open(export_path, 'wb') as f:
            pickle.dump(export_data, f)

    def _create_export_metadata(self, export_path: Path, export_format: str, include_metadata: bool):
        """Create metadata file for the export."""
        metadata_path = export_path.with_suffix('.meta.json')
        metadata = {
            "export_file": str(export_path.name),
            "export_format": export_format,
            "export_timestamp": datetime.now().isoformat(),
            "include_metadata": include_metadata,
            "file_size_bytes": export_path.stat().st_size if export_path.exists() else 0,
            "data_summary": {
                "total_posts": self.status_counters["total_posts_collected"],
                "infrastructure_posts": self.status_counters["infrastructure_posts"],
                "cache_hits": self.status_counters["cache_hits"],
                "cache_misses": self.status_counters["cache_misses"],
                "sentiment_analyses": self.status_counters["sentiment_analyses"],
                "location_extractions": self.status_counters["location_extractions"]
            }
        }
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)

    def _get_analysis_summary(self) -> Dict[str, Any]:
        """Get summary of all analysis results."""
        summary = {
            "total_posts": len(self.collected_posts),
            "platform_distribution": {},
            "sentiment_distribution": {},
            "quality_distribution": {},
            "keyword_frequency": {},
            "top_hashtags": [],
            "top_mentions": []
        }
        
        # Platform distribution
        for post in self.collected_posts:
            platform = post.get("platform", "unknown")
            summary["platform_distribution"][platform] = summary["platform_distribution"].get(platform, 0) + 1
        
        # Sentiment distribution
        for post in self.collected_posts:
            sentiment = str(post.get("sentiment_label", "unknown"))
            summary["sentiment_distribution"][sentiment] = summary["sentiment_distribution"].get(sentiment, 0) + 1
        
        # Quality distribution
        for post in self.collected_posts:
            quality = str(post.get("data_quality", "unknown"))
            summary["quality_distribution"][quality] = summary["quality_distribution"].get(quality, 0) + 1
        
        # Keyword frequency
        for post in self.collected_posts:
            text = post.get("text", "").lower()
            for keyword in self.monitoring_keywords:
                if keyword.lower() in text:
                    summary["keyword_frequency"][keyword] = summary["keyword_frequency"].get(keyword, 0) + 1
        
        # Top hashtags and mentions
        all_hashtags = []
        all_mentions = []
        for post in self.collected_posts:
            all_hashtags.extend(post.get("hashtags", []))
            all_mentions.extend(post.get("mentions", []))
        
        from collections import Counter
        summary["top_hashtags"] = Counter(all_hashtags).most_common(10)
        summary["top_mentions"] = Counter(all_mentions).most_common(10)
        
        return summary

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get detailed performance metrics."""
        return {
            "collection_performance": {
                "total_posts_collected": self.status_counters["total_posts_collected"],
                "infrastructure_posts": self.status_counters["infrastructure_posts"],
                "processing_errors": self.status_counters["processing_errors"],
                "error_rate": self._calculate_error_rate(),
                "average_processing_time": self._calculate_average_processing_time()
            },
            "cache_performance": {
                "cache_hits": self.status_counters["cache_hits"],
                "cache_misses": self.status_counters["cache_misses"],
                "cache_hit_rate": self._calculate_cache_hit_rate(),
                "cache_size": len(self.post_cache)
            },
            "platform_performance": {
                "successful_connections": self.status_counters["successful_platform_connections"],
                "failed_connections": self.status_counters["failed_platform_connections"],
                "connection_success_rate": self._calculate_connection_success_rate()
            },
            "analysis_performance": {
                "sentiment_analyses": self.status_counters["sentiment_analyses"],
                "location_extractions": self.status_counters["location_extractions"],
                "trend_analyses": self.status_counters["trend_analyses"]
            }
        }

    def _calculate_error_rate(self) -> float:
        """Calculate the error rate in processing."""
        total_processed = self.status_counters["total_posts_collected"]
        total_errors = self.status_counters["processing_errors"]
        
        if total_processed == 0:
            return 0.0
        
        return round(total_errors / total_processed, 3)

    def _calculate_cache_hit_rate(self) -> float:
        """Calculate the cache hit rate."""
        total_requests = self.status_counters["cache_hits"] + self.status_counters["cache_misses"]
        
        if total_requests == 0:
            return 0.0
        
        return round(self.status_counters["cache_hits"] / total_requests, 3)

    def _calculate_connection_success_rate(self) -> float:
        """Calculate the connection success rate."""
        total_connections = self.status_counters["successful_platform_connections"] + self.status_counters["failed_platform_connections"]
        
        if total_connections == 0:
            return 0.0
        
        return round(self.status_counters["successful_platform_connections"] / total_connections, 3)

    def _calculate_average_processing_time(self) -> float:
        """Calculate average processing time (placeholder)."""
        # This would be implemented with actual timing data
        return 0.3  # seconds

    def get_trend_analysis(self, keyword: str, platform: str = None) -> Dict[str, Any]:
        """
        Get trend analysis for a specific keyword.
        
        Args:
            keyword: Keyword to analyze
            platform: Specific platform to analyze (optional)
            
        Returns:
            Dictionary containing trend analysis results
        """
        logger.info(f"Analyzing trends for keyword: {keyword}")
        
        # Filter posts by keyword
        keyword_posts = [
            post for post in self.collected_posts 
            if keyword.lower() in post.get("text", "").lower()
        ]
        
        if not keyword_posts:
            return {"error": "No posts found for keyword", "keyword": keyword}
        
        # Filter by platform if specified
        if platform:
            keyword_posts = [post for post in keyword_posts if post.get("platform") == platform]
        
        # Analyze sentiment distribution
        sentiment_counts = {}
        for post in keyword_posts:
            sentiment = str(post.get("sentiment_label", "unknown"))
            sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
        
        # Analyze platform distribution
        platform_counts = {}
        for post in keyword_posts:
            platform_name = post.get("platform", "unknown")
            platform_counts[platform_name] = platform_counts.get(platform_name, 0) + 1
        
        # Calculate impact score
        total_engagement = sum(
            sum(post.get("engagement_metrics", {}).values()) 
            for post in keyword_posts
        )
        impact_score = min(1.0, total_engagement / 1000)  # Normalize to 0-1
        
        trend_analysis = {
            "keyword": keyword,
            "total_posts": len(keyword_posts),
            "sentiment_distribution": sentiment_counts,
            "platform_distribution": platform_counts,
            "impact_score": round(impact_score, 3),
            "analysis_timestamp": datetime.now().isoformat(),
            "sample_posts": keyword_posts[:5]  # Include sample posts
        }
        
        return trend_analysis

    def get_sentiment_summary(self, platform: str = None) -> Dict[str, Any]:
        """
        Get sentiment analysis summary.
        
        Args:
            platform: Specific platform to analyze (optional)
            
        Returns:
            Dictionary containing sentiment summary
        """
        logger.info("Generating sentiment summary")
        
        posts_to_analyze = self.collected_posts
        if platform:
            posts_to_analyze = [post for post in posts_to_analyze if post.get("platform") == platform]
        
        if not posts_to_analyze:
            return {"error": "No posts found for analysis"}
        
        # Calculate sentiment statistics
        sentiment_scores = [post.get("sentiment_score", 0) for post in posts_to_analyze]
        positive_posts = len([s for s in sentiment_scores if s > 0.1])
        negative_posts = len([s for s in sentiment_scores if s < -0.1])
        neutral_posts = len([s for s in sentiment_scores if -0.1 <= s <= 0.1])
        
        # Calculate average sentiment
        avg_sentiment = statistics.mean(sentiment_scores) if sentiment_scores else 0
        
        sentiment_summary = {
            "total_posts": len(posts_to_analyze),
            "positive_posts": positive_posts,
            "negative_posts": negative_posts,
            "neutral_posts": neutral_posts,
            "average_sentiment": round(avg_sentiment, 3),
            "sentiment_distribution": {
                "positive": round(positive_posts / len(posts_to_analyze), 3),
                "negative": round(negative_posts / len(posts_to_analyze), 3),
                "neutral": round(neutral_posts / len(posts_to_analyze), 3)
            },
            "platform": platform or "all",
            "analysis_timestamp": datetime.now().isoformat()
        }
        
        return sentiment_summary