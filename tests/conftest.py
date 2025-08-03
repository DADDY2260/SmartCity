"""
Pytest configuration and fixtures for CNM Project
Contains test setup, fixtures, and configuration
"""

import pytest
import asyncio
from typing import Dict, Any
from unittest.mock import Mock, patch
from pathlib import Path

# Add project root to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.config_manager import ConfigManager
from database.database_manager import DatabaseManager

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
def test_config() -> Dict[str, Any]:
    """
    Test configuration fixture
    
    TODO: Implement the following features:
    1. Environment-specific test configurations
    2. Test data setup and teardown
    3. Mock service configurations
    4. Test database setup
    5. Test API key management
    """
    return {
        "database": {
            "host": "localhost",
            "port": 5432,
            "name": "cnm_test",
            "user": "test_user",
            "password": "test_password"
        },
        "api": {
            "host": "127.0.0.1",
            "port": 8001,
            "debug": True,
            "workers": 1
        },
        "social_media": {
            "twitter_api_key": "test_key",
            "twitter_api_secret": "test_secret",
            "reddit_client_id": "test_id",
            "reddit_client_secret": "test_secret"
        },
        "satellite": {
            "nasa_api_key": "test_key",
            "data_directory": "./test_data/satellite"
        },
        "government": {
            "data_gov_api_key": "test_key",
            "cache_duration": 60
        },
        "sensor": {
            "mqtt_broker": "localhost",
            "mqtt_port": 1883,
            "sensor_types": ["traffic", "air_quality"]
        },
        "visual": {
            "camera_urls": ["http://test-camera.com"],
            "processing_interval": 60,
            "storage_path": "./test_data/visual"
        }
    }

@pytest.fixture(scope="session")
def config_manager(test_config):
    """
    Configuration manager fixture for testing
    
    TODO: Implement the following features:
    1. Test configuration validation
    2. Mock external service configurations
    3. Test environment setup
    4. Configuration isolation
    5. Test data management
    """
    # TODO: Create test configuration manager
    # TODO: Mock external service connections
    # TODO: Setup test environment variables
    # TODO: Create test data directories
    # TODO: Setup test database
    
    return ConfigManager()

@pytest.fixture(scope="session")
def test_database():
    """
    Test database fixture
    
    TODO: Implement the following features:
    1. Test database setup and teardown
    2. Test data seeding
    3. Database isolation
    4. Transaction rollback
    5. Performance testing setup
    """
    # TODO: Create test database connection
    # TODO: Setup test tables
    # TODO: Seed test data
    # TODO: Implement cleanup procedures
    # TODO: Add database performance monitoring
    
    return None

@pytest.fixture
def mock_social_media_client():
    """
    Mock social media client fixture
    
    TODO: Implement the following features:
    1. Mock API responses
    2. Rate limiting simulation
    3. Error scenario testing
    4. Network failure simulation
    5. Response time testing
    """
    mock_client = Mock()
    
    # Mock Twitter client
    mock_client.twitter_client = Mock()
    mock_client.twitter_client.search_tweets.return_value = [
        {
            "id": "123456",
            "text": "Huge pothole on Main Street!",
            "platform": "Twitter",
            "timestamp": "2024-01-01T12:00:00Z",
            "user": "test_user",
            "location": "Main Street",
            "retweet_count": 5,
            "favorite_count": 10
        }
    ]
    
    # Mock Reddit client
    mock_client.reddit_client = Mock()
    mock_client.reddit_client.search_posts.return_value = [
        {
            "id": "789012",
            "title": "Traffic congestion on Highway 101",
            "text": "Heavy traffic on Highway 101 this morning",
            "platform": "Reddit",
            "subreddit": "traffic",
            "timestamp": "2024-01-01T12:00:00Z",
            "author": "test_user",
            "score": 15,
            "num_comments": 3
        }
    ]
    
    return mock_client

@pytest.fixture
def mock_satellite_client():
    """
    Mock satellite data client fixture
    
    TODO: Implement the following features:
    1. Mock satellite imagery data
    2. Image processing simulation
    3. Change detection testing
    4. Data quality testing
    5. Coverage area testing
    """
    mock_client = Mock()
    
    # Mock satellite data
    mock_client.get_satellite_data.return_value = [
        {
            "id": "sat_001",
            "satellite_name": "Landsat-8",
            "sensor_type": "optical",
            "latitude_min": 37.0,
            "latitude_max": 37.1,
            "longitude_min": -122.0,
            "longitude_max": -121.9,
            "image_url": "https://test-satellite.com/image.tif",
            "acquired_at": "2024-01-01T12:00:00Z",
            "cloud_cover": 0.1,
            "infrastructure_detected": True,
            "change_detected": False
        }
    ]
    
    return mock_client

@pytest.fixture
def mock_government_client():
    """
    Mock government data client fixture
    
    TODO: Implement the following features:
    1. Mock government API responses
    2. Data format testing
    3. Update frequency testing
    4. Data validation testing
    5. API rate limiting simulation
    """
    mock_client = Mock()
    
    # Mock government data
    mock_client.get_government_data.return_value = [
        {
            "id": "gov_001",
            "source_name": "Department of Transportation",
            "data_type": "maintenance",
            "title": "Road maintenance schedule",
            "description": "Scheduled maintenance for city roads",
            "data_url": "https://test-gov.com/maintenance",
            "latitude": 37.7749,
            "longitude": -122.4194,
            "address": "San Francisco, CA",
            "published_at": "2024-01-01T12:00:00Z",
            "is_active": True,
            "is_verified": True
        }
    ]
    
    return mock_client

@pytest.fixture
def mock_sensor_client():
    """
    Mock sensor data client fixture
    
    TODO: Implement the following features:
    1. Mock IoT sensor data
    2. Sensor calibration testing
    3. Anomaly detection testing
    4. Data quality testing
    5. Sensor health monitoring
    """
    mock_client = Mock()
    
    # Mock sensor data
    mock_client.get_sensor_data.return_value = [
        {
            "id": "sensor_001",
            "sensor_id": "traffic_sensor_01",
            "sensor_type": "traffic",
            "sensor_location": "Main Street",
            "latitude": 37.7749,
            "longitude": -122.4194,
            "measurement_value": 45.5,
            "measurement_unit": "vehicles_per_minute",
            "measurement_type": "traffic_flow",
            "data_quality_score": 0.95,
            "is_anomaly": False,
            "confidence_score": 0.98,
            "recorded_at": "2024-01-01T12:00:00Z"
        }
    ]
    
    return mock_client

@pytest.fixture
def sample_infrastructure_issue():
    """
    Sample infrastructure issue fixture
    
    TODO: Implement the following features:
    1. Multiple issue types
    2. Different severity levels
    3. Various locations
    4. Different source types
    5. Historical issue data
    """
    return {
        "id": 1,
        "uuid": "550e8400-e29b-41d4-a716-446655440000",
        "title": "Large pothole on Main Street",
        "description": "Deep pothole causing traffic issues",
        "problem_type": "pothole",
        "severity": "high",
        "status": "reported",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "address": "Main Street, San Francisco, CA",
        "city": "San Francisco",
        "state": "CA",
        "country": "USA",
        "source_type": "social_media",
        "source_id": "twitter_123456",
        "source_url": "https://twitter.com/user/status/123456",
        "reported_at": "2024-01-01T12:00:00Z",
        "metadata": {
            "sentiment_score": -0.8,
            "engagement_score": 0.7,
            "confidence_score": 0.9
        },
        "tags": ["pothole", "traffic", "maintenance"],
        "priority_score": 0.85
    }

@pytest.fixture
def sample_social_media_post():
    """
    Sample social media post fixture
    
    TODO: Implement the following features:
    1. Multiple platform types
    2. Different sentiment scores
    3. Various engagement levels
    4. Different problem types
    5. Location variations
    """
    return {
        "id": 1,
        "uuid": "550e8400-e29b-41d4-a716-446655440001",
        "platform": "twitter",
        "platform_post_id": "123456789",
        "platform_user_id": "user123",
        "platform_username": "test_user",
        "text": "Huge pothole on Main Street! Almost broke my car. @cityhall please fix this!",
        "url": "https://twitter.com/test_user/status/123456789",
        "likes_count": 15,
        "shares_count": 5,
        "comments_count": 8,
        "views_count": 1000,
        "sentiment_score": -0.8,
        "sentiment_label": "negative",
        "problem_type": "pothole",
        "severity": "high",
        "extracted_location": "Main Street",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "posted_at": "2024-01-01T12:00:00Z",
        "collected_at": "2024-01-01T12:05:00Z",
        "hashtags": ["#pothole", "#traffic", "#maintenance"],
        "mentions": ["@cityhall"],
        "media_urls": [],
        "metadata": {
            "language": "en",
            "verified_user": False,
            "followers_count": 500
        }
    }

@pytest.fixture
def sample_sensor_data():
    """
    Sample sensor data fixture
    
    TODO: Implement the following features:
    1. Multiple sensor types
    2. Different measurement types
    3. Various quality scores
    4. Anomaly detection data
    5. Calibration information
    """
    return {
        "id": 1,
        "uuid": "550e8400-e29b-41d4-a716-446655440002",
        "sensor_id": "traffic_sensor_01",
        "sensor_type": "traffic",
        "sensor_location": "Main Street",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "measurement_value": 45.5,
        "measurement_unit": "vehicles_per_minute",
        "measurement_type": "traffic_flow",
        "data_quality_score": 0.95,
        "is_anomaly": False,
        "confidence_score": 0.98,
        "recorded_at": "2024-01-01T12:00:00Z",
        "received_at": "2024-01-01T12:00:05Z",
        "metadata": {
            "sensor_model": "TrafficFlow-2000",
            "firmware_version": "2.1.0",
            "battery_level": 0.85
        },
        "calibration_data": {
            "last_calibrated": "2023-12-01T00:00:00Z",
            "calibration_factor": 1.02,
            "accuracy": 0.98
        }
    }

@pytest.fixture
def mock_analysis_result():
    """
    Mock analysis result fixture
    
    TODO: Implement the following features:
    1. Multiple analysis types
    2. Different confidence scores
    3. Various processing times
    4. Error scenarios
    5. Model version tracking
    """
    return {
        "id": 1,
        "uuid": "550e8400-e29b-41d4-a716-446655440003",
        "analysis_type": "sentiment_analysis",
        "model_version": "v1.2.0",
        "algorithm_name": "BERT-Sentiment",
        "input_data_id": 1,
        "input_data_type": "social_media",
        "result_data": {
            "sentiment_score": -0.8,
            "sentiment_label": "negative",
            "confidence": 0.92,
            "keywords": ["pothole", "broken", "fix"],
            "emotions": {
                "anger": 0.7,
                "frustration": 0.6,
                "urgency": 0.8
            }
        },
        "confidence_score": 0.92,
        "processing_time": 0.15,
        "created_at": "2024-01-01T12:00:00Z",
        "is_valid": True,
        "error_message": None
    }

# Test utilities
class TestUtils:
    """
    Test utilities for common testing operations
    
    TODO: Implement the following features:
    1. Test data generators
    2. Mock service helpers
    3. Assertion utilities
    4. Performance testing helpers
    5. Integration test helpers
    """
    
    @staticmethod
    def create_test_issue(**kwargs):
        """Create a test infrastructure issue with default values"""
        default_issue = {
            "title": "Test Issue",
            "description": "Test description",
            "problem_type": "pothole",
            "severity": "medium",
            "status": "reported",
            "latitude": 37.7749,
            "longitude": -122.4194,
            "source_type": "test"
        }
        default_issue.update(kwargs)
        return default_issue
    
    @staticmethod
    def create_test_post(**kwargs):
        """Create a test social media post with default values"""
        default_post = {
            "text": "Test post about infrastructure",
            "platform": "twitter",
            "platform_post_id": "test_123",
            "sentiment_score": 0.0,
            "problem_type": "other"
        }
        default_post.update(kwargs)
        return default_post
    
    @staticmethod
    def create_test_sensor_data(**kwargs):
        """Create test sensor data with default values"""
        default_data = {
            "sensor_id": "test_sensor",
            "sensor_type": "traffic",
            "measurement_value": 50.0,
            "measurement_unit": "count",
            "measurement_type": "flow"
        }
        default_data.update(kwargs)
        return default_data 