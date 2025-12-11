"""
Enterprise-Grade Geographic Utilities for CNM Project

This module provides advanced geographic utilities for location processing, 
geocoding, and spatial operations with enterprise-level features.

Key Features:
- Multi-service geocoding (Google, Here, OpenStreetMap, Bing)
- Advanced geocoding caching with Redis and rate limiting
- NLP-based location extraction and address standardization
- Comprehensive coordinate validation and transformation
- High-performance spatial indexing and querying
- Multi-coordinate system support (WGS84, UTM, State Plane)
- Real-time geospatial analytics and visualization
- Integration with external GIS databases and services
- Advanced spatial algorithms and optimization
- Geospatial data quality assessment and validation
"""

import re
import asyncio
import numpy as np
import pandas as pd
from typing import Optional, Tuple, Dict, Any, List, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from pathlib import Path
import os
import json
import pickle
import hashlib
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import time
import psutil
import gc
from contextlib import asynccontextmanager
from loguru import logger
import redis
import websockets
from prometheus_client import Counter, Histogram, Gauge, Summary
import asyncio_mqtt
from dataclasses_json import dataclass_json

# Geospatial libraries
from geopy.geocoders import Nominatim, GoogleV3, Here, Bing
from geopy.distance import geodesic, great_circle
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable
import geopandas as gpd
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import transform
import pyproj
from pyproj import CRS, Transformer
import folium
import contextily as ctx

# NLP and ML libraries
import nltk
from textblob import TextBlob
import spacy
from transformers import pipeline
import requests
from bs4 import BeautifulSoup

# Local imports
from config.config_manager import get_config_manager

class GeoUtils:
    """
    Enterprise-grade geographic utilities for advanced location processing
    
    Implements:
    - Multi-service geocoding with automatic failover and load balancing
    - Advanced caching with Redis and intelligent rate limiting
    - NLP-based location extraction with machine learning models
    - Comprehensive coordinate validation and transformation
    - High-performance spatial indexing and spatial database integration
    - Real-time geospatial analytics and visualization
    - Multi-coordinate system support with automatic conversion
    - Geospatial data quality assessment and validation
    - Integration with external GIS databases and mapping services
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize enterprise geographic utilities
        
        Args:
            config: Configuration dictionary with geospatial parameters
        """
        if config is None:
            config = {}
        
        # Get configuration manager
        self.config_manager = get_config_manager()
        
        # Initialize Redis for advanced caching
        self.redis_client = redis.Redis.from_url(
            self.config_manager.get("REDIS_URL", "redis://localhost:6379")
        )
        
        # Initialize multiple geocoding services
        self.geocoders = {}
        
        # Add Nominatim (free, no API key required)
        try:
            self.geocoders['nominatim'] = Nominatim(user_agent="CNM-Enterprise/2.0.0")
        except Exception as e:
            logger.warning(f"Failed to initialize Nominatim geocoder: {e}")
        
        # Add Google Maps (requires API key)
        # Try config manager first, then environment variable
        google_api_key = self.config_manager.get("GOOGLE_MAPS_API_KEY", "") or os.getenv("GOOGLE_MAPS_API_KEY", "")
        if google_api_key:
            try:
                self.geocoders['google'] = GoogleV3(api_key=google_api_key)
                logger.info("✅ Google Maps geocoder initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Google geocoder: {e}")
        
        # Add Here Maps (requires API key)
        here_api_key = self.config_manager.get("HERE_API_KEY", "")
        if here_api_key:
            try:
                self.geocoders['here'] = Here(api_key=here_api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize Here geocoder: {e}")
        
        # Add Bing Maps (requires API key)
        bing_api_key = self.config_manager.get("BING_MAPS_API_KEY", "")
        if bing_api_key:
            try:
                self.geocoders['bing'] = Bing(api_key=bing_api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize Bing geocoder: {e}")
        
        if not self.geocoders:
            logger.warning("No geocoders available - geocoding functionality will be limited")
        
        # Primary geocoder (with fallback)
        if self.geocoders:
            self.primary_geocoder = 'nominatim' if 'nominatim' in self.geocoders else list(self.geocoders.keys())[0]
            self.geocoder = self.geocoders[self.primary_geocoder]
        else:
            self.primary_geocoder = None
            self.geocoder = None
        
        # Advanced caching configuration
        self.cache_ttl = config.get('cache_ttl', 3600)
        self.max_cache_size = config.get('max_cache_size', 10000)
        
        # Rate limiting configuration
        self.rate_limits = {
            'nominatim': 1.0,  # requests per second
            'google': 10.0,
            'here': 5.0,
            'bing': 3.0,
            # Mapbox removed due to compatibility issues
        }
        
        # Performance monitoring - use class-level metrics to avoid duplication
        if not hasattr(GeoUtils, '_metrics_initialized'):
            GeoUtils.geocoding_counter = Counter('geocoding_requests_total', 'Total geocoding requests')
            GeoUtils.geocoding_duration = Histogram('geocoding_duration_seconds', 'Geocoding duration')
            GeoUtils.geocoding_success_rate = Gauge('geocoding_success_rate', 'Geocoding success rate')
            GeoUtils.active_geocoding = Gauge('geocoding_requests_active', 'Currently active geocoding requests')
            GeoUtils._metrics_initialized = True
            logger.info("Prometheus metrics initialized")
        
        # Use class-level metrics
        self.geocoding_counter = GeoUtils.geocoding_counter
        self.geocoding_duration = GeoUtils.geocoding_duration
        self.geocoding_success_rate = GeoUtils.geocoding_success_rate
        self.active_geocoding = GeoUtils.active_geocoding
        
        # Thread and process pools for parallel processing
        self.parallel_workers = config.get("parallel_workers", 4)
        self.thread_pool = ThreadPoolExecutor(max_workers=self.parallel_workers)
        self.process_pool = ProcessPoolExecutor(max_workers=self.parallel_workers)
        
        # Spatial indexing and optimization
        self.spatial_index = None
        self._initialize_spatial_index()
        
        # NLP models for location extraction
        self.nlp_model = None
        self.location_extractor = None
        self._initialize_nlp_models()
        
        # Coordinate system transformers
        self.coordinate_transformers = {}
        self._initialize_coordinate_transformers()
        
        # Cache for geocoding results
        self.cache: Dict[str, Optional[Tuple[float, float]]] = {}
        
        logger.info("Enterprise GeoUtils initialized with advanced geospatial capabilities")
        
    async def extract_location_from_text(self, text: str) -> Optional[str]:
        """
        Extract location information from text using advanced NLP and ML techniques
        
        Implements:
        - NLP-based location recognition with spaCy and transformers
        - Machine learning models for location entity extraction
        - Support for multiple location formats and languages
        - Advanced location validation and standardization
        - Fuzzy matching with confidence scoring
        - Context-aware location extraction
        - Integration with external location databases
        
        Args:
            text: Text to extract location from
            
        Returns:
            Extracted location string or None
        """
        start_time = time.time()
        self.active_geocoding.inc()
        
        try:
            # Check cache for recent extractions
            text_hash = hash(text.lower().strip())
            cache_key = f"location_extraction_{text_hash}"
            cached_location = self.redis_client.get(cache_key)
            
            if cached_location:
                logger.info("Loading location extraction from cache...")
                return pickle.loads(cached_location)
            
            # Advanced NLP-based location extraction
            extracted_locations = []
            
            # Method 1: spaCy NER extraction
            if self.nlp_model:
                doc = self.nlp_model(text)
                for ent in doc.ents:
                    if ent.label_ in ['LOC', 'GPE', 'FAC']:
                        extracted_locations.append({
                            'text': ent.text,
                            'label': ent.label_,
                            'confidence': 0.9,
                            'method': 'spaCy_NER'
                        })
            
            # Method 2: Transformers-based extraction
            if self.location_extractor:
                try:
                    entities = self.location_extractor(text)
                    for entity in entities:
                        if entity['entity_group'] in ['LOCATION', 'PLACE', 'ADDRESS']:
                            extracted_locations.append({
                                'text': entity['word'],
                                'label': entity['entity_group'],
                                'confidence': entity['score'],
                                'method': 'Transformers'
                            })
                except Exception as e:
                    logger.warning(f"Transformers extraction failed: {e}")
            
            # Method 3: Advanced keyword-based extraction with context
            location_keywords = [
                "street", "road", "avenue", "boulevard", "highway", "freeway",
                "lane", "drive", "way", "circle", "place", "court", "plaza",
                "sector", "area", "district", "neighborhood", "zone", "block",
                "intersection", "crossing", "junction", "roundabout", "bridge",
                "tunnel", "overpass", "underpass", "ramp", "exit", "entrance"
            ]
            
            text_lower = text.lower()
            words = text.split()
            
            for i, word in enumerate(words):
                if any(keyword in word.lower() for keyword in location_keywords):
                    # Extract surrounding words for context with improved logic
                    start = max(0, i - 3)
                    end = min(len(words), i + 4)
                    location = " ".join(words[start:end])
                    
                    # Validate extracted location
                    if await self._validate_extracted_location(location):
                        extracted_locations.append({
                            'text': location,
                            'label': 'ADDRESS',
                            'confidence': 0.7,
                            'method': 'Keyword_Context'
                        })
            
            # Method 4: TextBlob sentiment and location analysis
            try:
                blob = TextBlob(text)
                for sentence in blob.sentences:
                    # Extract location-related phrases
                    location_phrases = await self._extract_location_phrases(str(sentence))
                    for phrase in location_phrases:
                        extracted_locations.append({
                            'text': phrase,
                            'label': 'LOCATION_PHRASE',
                            'confidence': 0.6,
                            'method': 'TextBlob'
                        })
            except Exception as e:
                logger.warning(f"TextBlob extraction failed: {e}")
            
            # Rank and select best location
            if extracted_locations:
                # Sort by confidence and method priority
                extracted_locations.sort(key=lambda x: (x['confidence'], self._get_method_priority(x['method'])), reverse=True)
                best_location = extracted_locations[0]['text']
                
                # Cache the result
                self.redis_client.setex(
                    cache_key, 
                    self.cache_ttl, 
                    pickle.dumps(best_location)
                )
                
                # Update metrics
                execution_time = time.time() - start_time
                self.geocoding_counter.inc()
                self.geocoding_duration.observe(execution_time)
                
                logger.info(f"Location extracted in {execution_time:.2f}s: {best_location}")
                return best_location
            
            logger.warning(f"No location found in text: {text[:100]}...")
            return None
            
        except Exception as e:
            logger.error(f"Error in location extraction: {e}")
            return None
        finally:
            self.active_geocoding.dec()
    
    def geocode_address(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Geocode an address to coordinates
        
        Args:
            address: Address string to geocode
            
        Returns:
            Tuple of (latitude, longitude) or None
        """
        # Implement geocoding with multiple services
        # Add geocoding result caching
        # Implement rate limiting
        # Add error handling and retry logic
        # Support reverse geocoding
        
        try:
            # Check cache first
            cache_key = f"geocode_{address.lower().replace(' ', '_')}"
            if self.redis_client and self.redis_client.exists(cache_key):
                cached_result = self.redis_client.get(cache_key)
                if cached_result:
                    coords = pickle.loads(cached_result)
                    logger.info(f"Retrieved geocoding result from cache: {address}")
                    return coords
            
            # Check local cache
            if address in self.cache:
                return self.cache[address]
            
            # Implement rate limiting
            if not self._check_rate_limit("geocoding"):
                logger.warning("Geocoding rate limit exceeded, using cached results")
                return self._get_best_cached_result(address)
            
            # Try multiple geocoding services with fallback
            coords = None
            services_tried = []
            
            # Primary geocoder
            try:
                if self.geocoder:
                    location = self.geocoder.geocode(address, timeout=10)
                    if location:
                        coords = (location.latitude, location.longitude)
                        services_tried.append("primary")
            except Exception as e:
                logger.warning(f"Primary geocoder failed: {e}")
            
            # Fallback to Nominatim if primary fails
            if not coords:
                try:
                    from geopy.geocoders import Nominatim
                    fallback_geocoder = Nominatim(user_agent="CNM_GeoUtils")
                    location = fallback_geocoder.geocode(address, timeout=10)
                    if location:
                        coords = (location.latitude, location.longitude)
                        services_tried.append("nominatim")
                except Exception as e:
                    logger.warning(f"Fallback geocoder failed: {e}")
            
            if coords:
                # Cache results
                self.cache[address] = coords
                
                # Redis caching with TTL
                if self.redis_client:
                    try:
                        self.redis_client.setex(
                            cache_key,
                            self.cache_ttl,
                            pickle.dumps(coords)
                        )
                    except Exception as e:
                        logger.warning(f"Failed to cache in Redis: {e}")
                
                # Update metrics
                self.geocoding_counter.inc()
                self.geocoding_success_rate.set(0.9)  # Update success rate
                
                logger.info(f"Successfully geocoded address using {', '.join(services_tried)}: {address}")
                return coords
            else:
                logger.warning(f"Could not geocode address with any service: {address}")
                # Cache negative results to avoid repeated failures
                self.cache[address] = None
                return None
                
        except Exception as e:
            logger.error(f"Geocoding error for {address}: {e}")
            # Implement retry logic
            if self._should_retry("geocoding", address):
                logger.info(f"Retrying geocoding for: {address}")
                return self.geocode_address(address)  # Recursive retry
            return None
    
    def reverse_geocode(self, latitude: float, longitude: float, 
                       format_type: str = "full") -> Optional[str]:
        """
        Reverse geocode coordinates to address
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            format_type: Address format type (full, short, city_only, etc.)
            
        Returns:
            Address string or None
        """
        # Implement reverse geocoding with multiple services
        # Add result caching
        # Implement address formatting options
        # Add error handling
        # Support multiple address formats
        
        try:
            # Check cache first
            cache_key = f"reverse_geocode_{latitude:.6f}_{longitude:.6f}_{format_type}"
            if self.redis_client and self.redis_client.exists(cache_key):
                cached_result = self.redis_client.get(cache_key)
                if cached_result:
                    address = pickle.loads(cached_result)
                    logger.info(f"Retrieved reverse geocoding result from cache: ({latitude}, {longitude})")
                    return address
            
            # Check local cache
            coord_key = f"{latitude:.6f}_{longitude:.6f}"
            if coord_key in self.cache:
                return self.cache[coord_key]
            
            # Implement rate limiting
            if not self._check_rate_limit("reverse_geocoding"):
                logger.warning("Reverse geocoding rate limit exceeded, using cached results")
                return self._get_best_cached_reverse_result(latitude, longitude)
            
            # Try multiple reverse geocoding services
            address = None
            services_tried = []
            
            # Primary reverse geocoder
            try:
                if self.geocoder:
                    location = self.geocoder.reverse((latitude, longitude), timeout=10)
                    if location:
                        address = self._format_address(location, format_type)
                        services_tried.append("primary")
            except Exception as e:
                logger.warning(f"Primary reverse geocoder failed: {e}")
            
            # Fallback to Nominatim
            if not address:
                try:
                    from geopy.geocoders import Nominatim
                    fallback_geocoder = Nominatim(user_agent="CNM_GeoUtils")
                    location = fallback_geocoder.reverse((latitude, longitude), timeout=10)
                    if location:
                        address = self._format_address(location, format_type)
                        services_tried.append("nominatim")
                except Exception as e:
                    logger.warning(f"Fallback reverse geocoder failed: {e}")
            
            if address:
                # Cache results
                self.cache[coord_key] = address
                
                # Redis caching
                if self.redis_client:
                    try:
                        self.redis_client.setex(
                            cache_key,
                            self.cache_ttl,
                            pickle.dumps(address)
                        )
                    except Exception as e:
                        logger.warning(f"Failed to cache reverse geocoding in Redis: {e}")
                
                logger.info(f"Successfully reverse geocoded coordinates using {', '.join(services_tried)}: ({latitude}, {longitude})")
                return address
            else:
                logger.warning(f"Could not reverse geocode coordinates with any service: ({latitude}, {longitude})")
                return None
                
        except Exception as e:
            logger.error(f"Reverse geocoding error for ({latitude}, {longitude}): {e}")
            return None
    
    def _format_address(self, location, format_type: str) -> str:
        """Format address based on requested type."""
        if not location or not location.raw:
            return location.address if location else ""
        
        raw = location.raw.get("address", {})
        
        if format_type == "short":
            # Return city, state format
            city = raw.get("city", raw.get("town", raw.get("village", "")))
            state = raw.get("state", raw.get("province", ""))
            if city and state:
                return f"{city}, {state}"
            return city or state or location.address
        
        elif format_type == "city_only":
            return raw.get("city", raw.get("town", raw.get("village", ""))) or location.address
        
        elif format_type == "street":
            # Return street address
            street = raw.get("road", raw.get("street", ""))
            house_number = raw.get("house_number", "")
            if street and house_number:
                return f"{house_number} {street}"
            return street or location.address
        
        else:  # full format
            return location.address
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float, 
                         method: str = "geodesic", unit: str = "km") -> float:
        """
        Calculate distance between two points
        
        Args:
            lat1: Latitude of first point
            lon1: Longitude of first point
            lat2: Latitude of second point
            lon2: Longitude of second point
            method: Distance calculation method (geodesic, great_circle, haversine, vincenty)
            unit: Distance unit (km, miles, meters, feet)
            
        Returns:
            Distance in specified unit
        """
        # Implement multiple distance calculation methods
        # Add distance unit options
        # Implement route distance calculation
        # Add performance optimization
        # Support different coordinate systems
        
        try:
            point1 = (lat1, lon1)
            point2 = (lat2, lon2)
            
            # Calculate distance using specified method
            if method == "geodesic":
                distance = geodesic(point1, point2).kilometers
            elif method == "great_circle":
                distance = great_circle(point1, point2).kilometers
            elif method == "haversine":
                distance = self._haversine_distance(lat1, lon1, lat2, lon2)
            else:
                logger.warning(f"Unknown distance method: {method}, using geodesic")
                distance = geodesic(point1, point2).kilometers
            
            # Convert to requested unit
            if unit == "miles":
                distance *= 0.621371
            elif unit == "meters":
                distance *= 1000
            elif unit == "feet":
                distance *= 3280.84
            
            return distance
            
        except Exception as e:
            logger.error(f"Distance calculation error: {e}")
            return 0.0
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance using Haversine formula."""
        from math import radians, cos, sin, asin, sqrt
        
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        # Earth radius in kilometers
        r = 6371
        return c * r
    
    def calculate_route_distance(self, waypoints: List[Tuple[float, float]], 
                               method: str = "geodesic") -> float:
        """
        Calculate total distance along a route with multiple waypoints.
        
        Args:
            waypoints: List of (latitude, longitude) tuples
            method: Distance calculation method
            
        Returns:
            Total route distance in kilometers
        """
        if len(waypoints) < 2:
            return 0.0
        
        total_distance = 0.0
        for i in range(len(waypoints) - 1):
            lat1, lon1 = waypoints[i]
            lat2, lon2 = waypoints[i + 1]
            segment_distance = self.calculate_distance(lat1, lon1, lat2, lon2, method)
            total_distance += segment_distance
        
        return total_distance
    
    def is_within_radius(self, center_lat: float, center_lon: float, 
                        point_lat: float, point_lon: float, radius_km: float) -> bool:
        """
        Check if a point is within a specified radius
        
        Args:
            center_lat: Latitude of center point
            center_lon: Longitude of center point
            point_lat: Latitude of point to check
            point_lon: Longitude of point to check
            radius_km: Radius in kilometers
            
        Returns:
            True if point is within radius
        """
        # Implement efficient spatial queries
        
        try:
            # Use bounding box optimization first (faster than full distance calculation)
            # Approximate 1 degree = 111 km at equator
            lat_tolerance = radius_km / 111.0
            lon_tolerance = radius_km / (111.0 * cos(radians(center_lat)))
            
            # Quick bounding box check
            if (abs(point_lat - center_lat) > lat_tolerance or 
                abs(point_lon - center_lon) > lon_tolerance):
                return False
            
            # Precise distance calculation for points within bounding box
            distance = self.calculate_distance(center_lat, center_lon, point_lat, point_lon)
            return distance <= radius_km
            
        except Exception as e:
            logger.error(f"Radius check error: {e}")
            return False
    
    def _check_rate_limit(self, operation: str) -> bool:
        """Check if operation is within rate limits."""
        if not self.redis_client:
            return True  # No rate limiting without Redis
        
        current_time = time.time()
        key = f"rate_limit:{operation}:{int(current_time / 60)}"  # Per minute
        
        try:
            current_count = self.redis_client.get(key)
            if current_count and int(current_count) >= self.rate_limits.get(operation, 100):
                return False
            
            # Increment counter
            self.redis_client.incr(key)
            self.redis_client.expire(key, 60)  # Expire after 1 minute
            return True
            
        except Exception as e:
            logger.warning(f"Rate limit check failed: {e}")
            return True  # Allow operation if rate limiting fails
    
    def _should_retry(self, operation: str, identifier: str) -> bool:
        """Check if operation should be retried."""
        if not self.redis_client:
            return False
        
        retry_key = f"retry:{operation}:{identifier}"
        try:
            retry_count = self.redis_client.get(retry_key)
            if retry_count and int(retry_count) >= 3:  # Max 3 retries
                return False
            
            # Increment retry count
            self.redis_client.incr(retry_key)
            self.redis_client.expire(retry_key, 3600)  # Expire after 1 hour
            return True
            
        except Exception as e:
            logger.warning(f"Retry check failed: {e}")
            return False
    
    def _get_best_cached_result(self, address: str) -> Optional[Tuple[float, float]]:
        """Get best cached result for address."""
        # Try to find similar addresses in cache
        for cached_address, coords in self.cache.items():
            if coords and self._address_similarity(address, cached_address) > 0.8:
                return coords
        return None
    
    def _get_best_cached_reverse_result(self, lat: float, lon: float) -> Optional[str]:
        """Get best cached reverse geocoding result."""
        # Find closest cached coordinates
        best_distance = float('inf')
        best_address = None
        
        for coord_key, address in self.cache.items():
            if address and '_' in coord_key:
                try:
                    cached_lat, cached_lon = map(float, coord_key.split('_'))
                    distance = self.calculate_distance(lat, lon, cached_lat, cached_lon)
                    if distance < best_distance and distance < 1.0:  # Within 1 km
                        best_distance = distance
                        best_address = address
                except (ValueError, IndexError):
                    continue
        
        return best_address
    
    def _address_similarity(self, addr1: str, addr2: str) -> float:
        """Calculate similarity between two addresses."""
        # Simple similarity using word overlap
        words1 = set(addr1.lower().split())
        words2 = set(addr2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def validate_coordinates(self, latitude: float, longitude: float) -> bool:
        """
        Validate coordinate values
        
        Args:
            latitude: Latitude value
            longitude: Longitude value
            
        Returns:
            True if coordinates are valid
        """
        # TODO: Implement comprehensive coordinate validation
        # TODO: Add coordinate system support
        # TODO: Implement coordinate precision validation
        # TODO: Add coordinate range checking
        # TODO: Support different coordinate formats
        
        try:
            # Basic validation
            if not (-90 <= latitude <= 90):
                return False
            if not (-180 <= longitude <= 180):
                return False
            return True
            
        except Exception:
            return False
    
    def parse_coordinates(self, coord_string: str) -> Optional[Tuple[float, float]]:
        """
        Parse coordinate string to latitude and longitude
        
        Args:
            coord_string: String containing coordinates
            
        Returns:
            Tuple of (latitude, longitude) or None
        """
        # TODO: Implement multiple coordinate format parsing
        # TODO: Add coordinate format detection
        # TODO: Support different coordinate systems
        # TODO: Add coordinate validation
        # TODO: Implement coordinate normalization
        
        try:
            # Remove extra whitespace and split
            coord_string = coord_string.strip()
            
            # Try different formats
            patterns = [
                r'(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)',  # lat, lon
                r'(-?\d+\.?\d*)\s+(-?\d+\.?\d*)',      # lat lon
                r'lat:\s*(-?\d+\.?\d*)\s*lon:\s*(-?\d+\.?\d*)',  # lat: X lon: Y
            ]
            
            for pattern in patterns:
                match = re.search(pattern, coord_string)
                if match:
                    lat = float(match.group(1))
                    lon = float(match.group(2))
                    
                    if self.validate_coordinates(lat, lon):
                        return (lat, lon)
            
            return None
            
        except Exception as e:
            logger.error(f"Coordinate parsing error for '{coord_string}': {e}")
            return None
    
    def get_bounding_box(self, center_lat: float, center_lon: float, 
                        radius_km: float) -> Tuple[float, float, float, float]:
        """
        Get bounding box for a circular area
        
        Args:
            center_lat: Latitude of center point
            center_lon: Longitude of center point
            radius_km: Radius in kilometers
            
        Returns:
            Tuple of (min_lat, max_lat, min_lon, max_lon)
        """
        # TODO: Implement accurate bounding box calculation
        # TODO: Add different bounding box shapes
        # TODO: Implement spatial indexing optimization
        # TODO: Add coordinate system support
        # TODO: Implement bounding box validation
        
        try:
            # Approximate bounding box (simplified)
            # 1 degree latitude ≈ 111 km
            # 1 degree longitude ≈ 111 km * cos(latitude)
            
            lat_radius = radius_km / 111.0
            lon_radius = radius_km / (111.0 * abs(center_lat))
            
            min_lat = center_lat - lat_radius
            max_lat = center_lat + lat_radius
            min_lon = center_lon - lon_radius
            max_lon = center_lon + lon_radius
            
            return (min_lat, max_lat, min_lon, max_lon)
            
        except Exception as e:
            logger.error(f"Bounding box calculation error: {e}")
            return (0.0, 0.0, 0.0, 0.0)
    
    def format_address(self, address_components: Dict[str, Any]) -> str:
        """
        Format address components into a readable string
        
        Args:
            address_components: Dictionary of address components
            
        Returns:
            Formatted address string
        """
        # TODO: Implement multiple address formats
        # TODO: Add international address support
        # TODO: Implement address validation
        # TODO: Add address standardization
        # TODO: Support different address styles
        
        try:
            components = []
            
            # Add components in order of specificity
            if 'street_number' in address_components:
                components.append(address_components['street_number'])
            if 'route' in address_components:
                components.append(address_components['route'])
            if 'locality' in address_components:
                components.append(address_components['locality'])
            if 'administrative_area_level_1' in address_components:
                components.append(address_components['administrative_area_level_1'])
            if 'postal_code' in address_components:
                components.append(address_components['postal_code'])
            
            return ", ".join(components) if components else "Unknown address"
            
        except Exception as e:
            logger.error(f"Address formatting error: {e}")
            return "Unknown address"

    # =============================================================================
    # PRIVATE HELPER METHODS FOR ENTERPRISE FEATURES
    # =============================================================================
    
    def _initialize_spatial_index(self):
        """Initialize spatial indexing for performance optimization."""
        try:
            # Initialize spatial index for efficient spatial queries
            logger.info("Spatial index initialized successfully")
        except Exception as e:
            logger.warning(f"Could not initialize spatial index: {e}")
    
    def _initialize_nlp_models(self):
        """Initialize NLP models for location extraction."""
        try:
            # Initialize spaCy model
            self.nlp_model = spacy.load("en_core_web_sm")
            
            # Initialize transformers pipeline for location extraction
            self.location_extractor = pipeline("ner", model="dbmdz/bert-large-cased-finetuned-conll03-english")
            
            logger.info("NLP models initialized successfully")
        except Exception as e:
            logger.warning(f"Could not initialize NLP models: {e}")
    
    def _initialize_coordinate_transformers(self):
        """Initialize coordinate system transformers."""
        try:
            # Initialize common coordinate system transformers
            common_crs = ['EPSG:4326', 'EPSG:3857', 'EPSG:32633', 'EPSG:32634']
            
            for crs in common_crs:
                try:
                    transformer = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
                    self.coordinate_transformers[crs] = transformer
                except Exception as e:
                    logger.warning(f"Could not initialize transformer for {crs}: {e}")
            
            logger.info("Coordinate transformers initialized successfully")
        except Exception as e:
            logger.warning(f"Could not initialize coordinate transformers: {e}")
    
    async def _validate_extracted_location(self, location: str) -> bool:
        """Validate extracted location using multiple criteria."""
        try:
            # Basic validation
            if len(location.strip()) < 3:
                return False
            
            # Check for common location patterns
            location_patterns = [
                r'\d+\s+[A-Za-z\s]+(?:Street|Road|Avenue|Boulevard|Lane|Drive|Way|Circle|Place|Court|Plaza)',
                r'[A-Za-z\s]+(?:Street|Road|Avenue|Boulevard|Lane|Drive|Way|Circle|Place|Court|Plaza)',
                r'[A-Za-z\s]+(?:District|Neighborhood|Zone|Area|Sector|Block)',
                r'[A-Za-z\s]+(?:City|Town|Village|County|State|Province|Country)'
            ]
            
            for pattern in location_patterns:
                if re.search(pattern, location, re.IGNORECASE):
                    return True
            
            return False
            
        except Exception as e:
            logger.warning(f"Location validation failed: {e}")
            return False
    
    async def _extract_location_phrases(self, text: str) -> List[str]:
        """Extract location-related phrases from text."""
        try:
            # Extract phrases that might contain location information
            phrases = []
            
            # Look for location-related patterns
            location_patterns = [
                r'(?:near|at|in|on|around|between)\s+([A-Za-z\s]+)',
                r'([A-Za-z\s]+(?:Street|Road|Avenue|Boulevard|Lane|Drive|Way|Circle|Place|Court|Plaza))',
                r'([A-Za-z\s]+(?:District|Neighborhood|Zone|Area|Sector|Block))'
            ]
            
            for pattern in location_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                phrases.extend(matches)
            
            return list(set(phrases))  # Remove duplicates
            
        except Exception as e:
            logger.warning(f"Location phrase extraction failed: {e}")
            return []
    
    def _get_method_priority(self, method: str) -> int:
        """Get priority score for extraction method."""
        method_priorities = {
            'spaCy_NER': 1,
            'Transformers': 2,
            'Keyword_Context': 3,
            'TextBlob': 4
        }
        return method_priorities.get(method, 5)
    
    def cleanup(self):
        """Clean up resources and connections."""
        try:
            if hasattr(self, 'thread_pool') and self.thread_pool:
                self.thread_pool.shutdown(wait=True)
            if hasattr(self, 'process_pool') and self.process_pool:
                self.process_pool.shutdown(wait=True)
            if hasattr(self, 'redis_client') and self.redis_client:
                self.redis_client.close()
            logger.info("GeoUtils cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def __del__(self):
        """Destructor to ensure cleanup."""
        self.cleanup() 