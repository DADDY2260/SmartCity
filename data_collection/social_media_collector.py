"""
Social Media Data collector
This module is used to collect data from social media platforms
-Twitter
- Instagram
- Reddit
- Facebook
- LinkedIn
- Other social media Platforms
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger

class SocialMediaCollector:
    """
    collects infrastructure data from social media platforms

    this class handles:
    -real time monitoring of social media platforms
    - filtering posts for infrastructure related content
    - extracting relevant information
    - storing data for analysis
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the social media collector.

        Args:
        config: Configuration dictionary containing API keys and settings
        Example:{
        "twitter_api_key": "your_key_here",
        "reddit_client_id": "your_id_here",
        "monitoring_keywords": ["potholes","traffic","road damage"]
        }
        """
        self.config = config
        self.monitoring_keywords = config.get("monitoring_keywords",[
            "potholes", "traffic","road damage","infrastructure","roadwork","road damage","street light","water logging","drainage","road repair","road closure","road blockage","road accident","road congestion","road maintenance","road construction","road repair","road closure","road blockage","road accident","road congestion","road maintenance","road construction"
        ])

        #initialize API clients(we'll add these later)
        self.twitter_client = None
        self.reddit_client = None 
        self.instagram_client = None
        self.facebook_client = None
        self.linkedin_client = None
        self.other_clients = []

        logger.info(f"SocialMediaCollector Initialized with {len(self.monitoring_keywords)} keywords")

    async def start_monitoring(self):
        """
        start monitoring social media for infrastructure complaints

        This method:
        1. connects to social media APIs 
        2. Sets up real time monitoring
        3. begins collecting posts
        """

        logger.info("Starting social media monitoring...")

        # TODO: Implement API connections
        # TODO: Set up real time monitoring
        # TODO: Start Data collection

        logger.info("Social Media Monitoring Started successfully")

    async def get_latest_data(self) -> List[Dict[str, Any]]:
        """
        Get the latest social media data related to infrastructure

        Returns:
        List of social media posts with infrastructure complaints
        Each post contains: text, platform, timestamp, location, sentiment, and other relevant metadata
        """
        logger.info("collecting latest social media data...")

        # TODO: Implement data collection from each platform
        # TODO: Filter for Infrastructure related content
        # TODO: extract relevant information

        #placeholder return which will be implemented later
        sample_data = [
            {
                "Text": "Huge Pothole on the road! Almost Broke my car",
                "Platform": "Twitter",
                "Timestamp": datetime.now(),
                "Location": "Main Road/street",
                "Problem_type": "pothole",
                "severity": "high",
                "sentiment": "negative",
            }
        ]

        return sample_data

    async def filter_infrastructure_posts(self, posts: List[Dict]) -> List[Dict]:
        """
        Filter posts to only include infrastructure related content

        Args:
        Posts: Raw social media posts from various platforms

        Returns:
        Filtered posts that mentions infrastructure problems
        """
        filtered_posts = []

        for post in posts:
            post_text = post.get("Text","").lower()

            #check if post contains any of the monitoring keywords
            for keyword in self.monitoring_keywords:
                if keyword.lower() in post_text:
                    filtered_posts.append(post)
                    break

        logger.info(f"Filtered {len(posts)} posts down to {len(filtered_posts)} infrastructure related posts")
        return filtered_posts

    def extract_location(self, post_text: str) -> Optional[str]:
        """
        Extract location from a social media post

        Args:
        post_text: The text content of the post

        Returns:
        Extracted location or None if not found
        """
        #TODO: Implement Location extraction using NLP
        # This could be Named Entity Recognition (NER)
        # Simple Keyword based approach for now
        location_keywords = ["street","road","highway","sector","circle"]

        for keyword in location_keywords:
            if keyword in post_text.lower():
                #extract the word before and after the keyword
                words = post_text.split()
                for i, word in enumerate(words):
                    if keyword.lower() in word.lower():
                        if i > 0:
                            return words[i-1] + " " + word
                        else:
                            return word

        return None

    def classify_problem_type(self, post_text: str) -> str:
        """
        Classify the type of infrastructure problem mentioned in the post

        Args:
        post_text: The text content of the post

        Returns:
        Problem type(e.g. pothole, traffic, road damage, street light, water logging, drainage, road repair, road closure, road blockage, road accident, road congestion, road maintenance, road construction)
        """
        # TODO: Implement more sophisticated classification
        # this could use machine learning models
        problem_keywords = {
            "pothole": ["pothole", "hole", "crack", "broken road"],
            "traffic": ["traffic", "congestion", "jam", "road blockage"],
            "Street Light": ["street light", "light", "illumination", "dark","lamp"],
            "drainage": ["water","flood","drainage","water logging"],
            "signal": ["signal","traffic light","red light"]
        }

        post_text_lower = post_text.lower()

        for problem_type, keywords in problem_keywords.items():
            for keyword in keywords:
                if keyword in post_text_lower:
                    return problem_type

        return "other"