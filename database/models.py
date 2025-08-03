"""
Database Models for CNM Project
Defines SQLAlchemy models for all data types
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, Boolean, JSON, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

Base = declarative_base()

class IssueSeverity(enum.Enum):
    """Infrastructure issue severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class IssueStatus(enum.Enum):
    """Infrastructure issue status"""
    REPORTED = "reported"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"

class ProblemType(enum.Enum):
    """Types of infrastructure problems"""
    POTHOLE = "pothole"
    TRAFFIC = "traffic"
    STREET_LIGHT = "street_light"
    DRAINAGE = "drainage"
    SIGNAL = "signal"
    ROAD_DAMAGE = "road_damage"
    WATER_LOGGING = "water_logging"
    OTHER = "other"

class PlatformType(enum.Enum):
    """Social media platforms"""
    TWITTER = "twitter"
    REDDIT = "reddit"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    OTHER = "other"

class InfrastructureIssue(Base):
    """
    Infrastructure issues reported through various sources
    
    TODO: Add the following features:
    1. Geospatial indexing for location queries
    2. Full-text search capabilities
    3. Issue categorization and tagging
    4. Priority scoring algorithm
    5. Historical issue tracking
    """
    __tablename__ = "infrastructure_issues"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Basic information
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    problem_type = Column(Enum(ProblemType), nullable=False)
    severity = Column(Enum(IssueSeverity), default=IssueSeverity.MEDIUM)
    status = Column(Enum(IssueStatus), default=IssueStatus.REPORTED)
    
    # Location information
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String(500), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    
    # Source information
    source_type = Column(String(50), nullable=False)  # social_media, sensor, satellite, government
    source_id = Column(String(255), nullable=True)  # ID from source system
    source_url = Column(String(500), nullable=True)
    
    # Metadata
    reported_at = Column(DateTime, default=datetime.utcnow)
    confirmed_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Additional data
    metadata = Column(JSON, nullable=True)  # Store additional structured data
    tags = Column(JSON, nullable=True)  # Array of tags
    priority_score = Column(Float, default=0.0)  # Calculated priority score
    
    # Relationships
    social_media_posts = relationship("SocialMediaPost", back_populates="infrastructure_issue")
    sensor_data = relationship("SensorData", back_populates="infrastructure_issue")
    
    def __repr__(self):
        return f"<InfrastructureIssue(id={self.id}, problem_type={self.problem_type}, severity={self.severity})>"

class SocialMediaPost(Base):
    """
    Social media posts related to infrastructure issues
    
    TODO: Add the following features:
    1. Sentiment analysis results storage
    2. User engagement metrics
    3. Content moderation flags
    4. Duplicate detection
    5. Content classification
    """
    __tablename__ = "social_media_posts"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Platform information
    platform = Column(Enum(PlatformType), nullable=False)
    platform_post_id = Column(String(255), nullable=False)  # Original post ID
    platform_user_id = Column(String(255), nullable=True)
    platform_username = Column(String(255), nullable=True)
    
    # Content
    text = Column(Text, nullable=False)
    title = Column(String(500), nullable=True)  # For Reddit posts
    url = Column(String(500), nullable=True)
    
    # Engagement metrics
    likes_count = Column(Integer, default=0)
    shares_count = Column(Integer, default=0)
    comments_count = Column(Integer, default=0)
    views_count = Column(Integer, default=0)
    
    # Analysis results
    sentiment_score = Column(Float, nullable=True)  # -1 to 1
    sentiment_label = Column(String(50), nullable=True)  # positive, negative, neutral
    problem_type = Column(Enum(ProblemType), nullable=True)
    severity = Column(Enum(IssueSeverity), nullable=True)
    
    # Location extraction
    extracted_location = Column(String(500), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    # Metadata
    posted_at = Column(DateTime, nullable=False)
    collected_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    # Additional data
    hashtags = Column(JSON, nullable=True)  # Array of hashtags
    mentions = Column(JSON, nullable=True)  # Array of user mentions
    media_urls = Column(JSON, nullable=True)  # Array of media URLs
    metadata = Column(JSON, nullable=True)  # Platform-specific metadata
    
    # Relationships
    infrastructure_issue_id = Column(Integer, ForeignKey("infrastructure_issues.id"), nullable=True)
    infrastructure_issue = relationship("InfrastructureIssue", back_populates="social_media_posts")
    
    def __repr__(self):
        return f"<SocialMediaPost(id={self.id}, platform={self.platform}, sentiment={self.sentiment_label})>"

class SensorData(Base):
    """
    IoT sensor data for infrastructure monitoring
    
    TODO: Add the following features:
    1. Sensor calibration data
    2. Data quality indicators
    3. Anomaly detection results
    4. Sensor health monitoring
    5. Data aggregation functions
    """
    __tablename__ = "sensor_data"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Sensor information
    sensor_id = Column(String(255), nullable=False, index=True)
    sensor_type = Column(String(100), nullable=False)  # traffic, air_quality, noise, vibration
    sensor_location = Column(String(500), nullable=True)
    
    # Location
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    # Measurements
    measurement_value = Column(Float, nullable=False)
    measurement_unit = Column(String(50), nullable=False)
    measurement_type = Column(String(100), nullable=False)  # temperature, humidity, pressure, etc.
    
    # Quality indicators
    data_quality_score = Column(Float, default=1.0)  # 0 to 1
    is_anomaly = Column(Boolean, default=False)
    confidence_score = Column(Float, default=1.0)  # 0 to 1
    
    # Timestamps
    recorded_at = Column(DateTime, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    # Additional data
    metadata = Column(JSON, nullable=True)  # Sensor-specific metadata
    calibration_data = Column(JSON, nullable=True)  # Calibration information
    
    # Relationships
    infrastructure_issue_id = Column(Integer, ForeignKey("infrastructure_issues.id"), nullable=True)
    infrastructure_issue = relationship("InfrastructureIssue", back_populates="sensor_data")
    
    def __repr__(self):
        return f"<SensorData(id={self.id}, sensor_type={self.sensor_type}, value={self.measurement_value})>"

class SatelliteData(Base):
    """
    Satellite imagery and data for infrastructure monitoring
    
    TODO: Add the following features:
    1. Image processing results
    2. Change detection algorithms
    3. Coverage area calculations
    4. Data compression and storage optimization
    5. Multi-spectral analysis
    """
    __tablename__ = "satellite_data"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Satellite information
    satellite_name = Column(String(100), nullable=False)  # Landsat, Sentinel, etc.
    mission_id = Column(String(255), nullable=True)
    sensor_type = Column(String(100), nullable=False)  # optical, radar, thermal
    
    # Coverage area
    latitude_min = Column(Float, nullable=False)
    latitude_max = Column(Float, nullable=False)
    longitude_min = Column(Float, nullable=False)
    longitude_max = Column(Float, nullable=False)
    
    # Image information
    image_url = Column(String(500), nullable=True)
    image_path = Column(String(500), nullable=True)  # Local storage path
    image_resolution = Column(Float, nullable=True)  # meters per pixel
    image_format = Column(String(50), nullable=True)  # GeoTIFF, JPEG, etc.
    
    # Acquisition details
    acquired_at = Column(DateTime, nullable=False)
    processed_at = Column(DateTime, nullable=True)
    cloud_cover = Column(Float, nullable=True)  # Percentage of cloud cover
    
    # Analysis results
    infrastructure_detected = Column(Boolean, default=False)
    change_detected = Column(Boolean, default=False)
    analysis_confidence = Column(Float, default=0.0)  # 0 to 1
    
    # Additional data
    bands = Column(JSON, nullable=True)  # Available spectral bands
    metadata = Column(JSON, nullable=True)  # Satellite-specific metadata
    processing_results = Column(JSON, nullable=True)  # Analysis results
    
    def __repr__(self):
        return f"<SatelliteData(id={self.id}, satellite={self.satellite_name}, acquired={self.acquired_at})>"

class GovernmentData(Base):
    """
    Government and official data sources
    
    TODO: Add the following features:
    1. Data source validation
    2. Update frequency tracking
    3. Data format standardization
    4. API rate limiting
    5. Data quality assessment
    """
    __tablename__ = "government_data"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Source information
    source_name = Column(String(255), nullable=False)  # Department name
    source_url = Column(String(500), nullable=True)
    data_type = Column(String(100), nullable=False)  # traffic, maintenance, permits, etc.
    
    # Data content
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    data_url = Column(String(500), nullable=True)
    
    # Location
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    address = Column(String(500), nullable=True)
    
    # Timestamps
    published_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, default=datetime.utcnow)
    
    # Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Additional data
    metadata = Column(JSON, nullable=True)  # Source-specific metadata
    tags = Column(JSON, nullable=True)  # Array of tags
    
    def __repr__(self):
        return f"<GovernmentData(id={self.id}, source={self.source_name}, type={self.data_type})>"

class AnalysisResult(Base):
    """
    Results from various analysis processes
    
    TODO: Add the following features:
    1. Analysis pipeline tracking
    2. Model version management
    3. Confidence scoring
    4. Result validation
    5. Performance metrics
    """
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Analysis information
    analysis_type = Column(String(100), nullable=False)  # sentiment, damage_detection, etc.
    model_version = Column(String(100), nullable=True)
    algorithm_name = Column(String(100), nullable=True)
    
    # Input data
    input_data_id = Column(Integer, nullable=False)  # ID of analyzed data
    input_data_type = Column(String(100), nullable=False)  # social_media, sensor, satellite
    
    # Results
    result_data = Column(JSON, nullable=False)  # Analysis results
    confidence_score = Column(Float, default=0.0)  # 0 to 1
    processing_time = Column(Float, nullable=True)  # seconds
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Status
    is_valid = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<AnalysisResult(id={self.id}, type={self.analysis_type}, confidence={self.confidence_score})>" 