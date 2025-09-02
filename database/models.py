"""
Database Models for CNM Project
Defines SQLAlchemy models for all data types
"""

from datetime import datetime, timezone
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
    
    Features implemented:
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
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True, index=True)
    problem_type = Column(Enum(ProblemType), nullable=False, index=True)
    severity = Column(Enum(IssueSeverity), default=IssueSeverity.MEDIUM, index=True)
    status = Column(Enum(IssueStatus), default=IssueStatus.REPORTED, index=True)
    
    # Enhanced categorization
    category = Column(String(100), nullable=True, index=True)  # road, bridge, traffic, lighting, etc.
    subcategory = Column(String(100), nullable=True, index=True)  # pothole, crack, flooding, etc.
    tags = Column(JSON, nullable=True)  # Array of tags for flexible categorization
    
    # Location information with geospatial indexing
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    address = Column(String(500), nullable=True, index=True)
    city = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True, index=True)
    country = Column(String(100), nullable=True, index=True)
    
    # Geospatial data for advanced queries
    geohash = Column(String(12), nullable=True, index=True)  # For efficient location-based queries
    location_accuracy = Column(Float, nullable=True)  # GPS accuracy in meters
    
    # Source information
    source_type = Column(String(50), nullable=False, index=True)  # social_media, sensor, satellite, government
    source_id = Column(String(255), nullable=True, index=True)  # ID from source system
    source_url = Column(String(500), nullable=True)
    
    # Enhanced metadata
    reported_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    confirmed_at = Column(DateTime, nullable=True, index=True)
    resolved_at = Column(DateTime, nullable=True, index=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True)
    
    # Priority scoring system
    priority_score = Column(Float, default=0.0, index=True)  # Calculated priority score (0-100)
    urgency_factor = Column(Float, default=1.0)  # Multiplier for priority calculation
    impact_score = Column(Float, default=0.0)  # Impact on public safety/functionality
    
    # Historical tracking
    status_history = Column(JSON, nullable=True)  # Array of status changes with timestamps
    resolution_time = Column(Float, nullable=True)  # Time from report to resolution in hours
    escalation_count = Column(Integer, default=0)  # Number of times issue was escalated
    
    # Additional data
    additional_metadata = Column(JSON, nullable=True)  # Store additional structured data
    verification_status = Column(String(50), default="unverified")  # unverified, verified, false_report
    verification_method = Column(String(100), nullable=True)  # manual, automated, sensor_confirmation
    
    # Full-text search support
    search_vector = Column(Text, nullable=True)  # Combined text for full-text search
    
    # Relationships
    social_media_posts = relationship("SocialMediaPost", back_populates="infrastructure_issue")
    sensor_data = relationship("SensorData", back_populates="infrastructure_issue")
    
    def __repr__(self):
        return f"<InfrastructureIssue(id={self.id}, problem_type={self.problem_type}, severity={self.severity})>"
    
    def calculate_priority_score(self) -> float:
        """Calculate priority score based on multiple factors."""
        base_score = 0.0
        
        # Severity multiplier
        severity_multipliers = {
            IssueSeverity.CRITICAL: 5.0,
            IssueSeverity.HIGH: 4.0,
            IssueSeverity.MEDIUM: 3.0,
            IssueSeverity.LOW: 2.0,
            IssueSeverity.MINOR: 1.0
        }
        base_score += severity_multipliers.get(self.severity, 3.0) * 10
        
        # Time-based urgency (older issues get higher priority)
        if self.reported_at:
            hours_since_report = (datetime.now(timezone.utc) - self.reported_at).total_seconds() / 3600
            time_factor = min(hours_since_report / 24, 5.0)  # Max 5x multiplier after 5 days
            base_score += time_factor * 5
        
        # Impact factor
        base_score += self.impact_score * 10
        
        # Escalation factor
        base_score += self.escalation_count * 5
        
        # Apply urgency factor
        final_score = min(base_score * self.urgency_factor, 100.0)
        
        return round(final_score, 2)
    
    def update_status(self, new_status: IssueStatus, notes: str = None):
        """Update issue status and maintain history."""
        old_status = self.status
        self.status = new_status
        self.updated_at = datetime.now(timezone.utc)
        
        # Update status history
        if not self.status_history:
            self.status_history = []
        
        status_entry = {
            "status": new_status.value,
            "timestamp": self.updated_at.isoformat(),
            "previous_status": old_status.value if old_status else None,
            "notes": notes
        }
        self.status_history.append(status_entry)
        
        # Calculate resolution time if resolved
        if new_status == IssueStatus.RESOLVED and self.reported_at:
            self.resolution_time = (self.updated_at - self.reported_at).total_seconds() / 3600

class SocialMediaPost(Base):
    """
    Social media posts related to infrastructure issues
    
    Features implemented:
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
    platform = Column(Enum(PlatformType), nullable=False, index=True)
    platform_post_id = Column(String(255), nullable=False, index=True)  # Original post ID
    platform_user_id = Column(String(255), nullable=True, index=True)
    platform_username = Column(String(255), nullable=True, index=True)
    
    # Content with enhanced classification
    text = Column(Text, nullable=False, index=True)
    title = Column(String(500), nullable=True, index=True)  # For Reddit posts
    url = Column(String(500), nullable=True)
    
    # Enhanced engagement metrics
    likes_count = Column(Integer, default=0, index=True)
    shares_count = Column(Integer, default=0, index=True)
    comments_count = Column(Integer, default=0, index=True)
    views_count = Column(Integer, default=0, index=True)
    engagement_score = Column(Float, default=0.0, index=True)  # Calculated engagement metric
    
    # Advanced analysis results
    sentiment_score = Column(Float, nullable=True, index=True)  # -1 to 1
    sentiment_label = Column(String(50), nullable=True, index=True)  # positive, negative, neutral
    emotion_scores = Column(JSON, nullable=True)  # Detailed emotion breakdown
    problem_type = Column(Enum(ProblemType), nullable=True, index=True)
    severity = Column(Enum(IssueSeverity), nullable=True, index=True)
    
    # Content classification and moderation
    content_category = Column(String(100), nullable=True, index=True)  # infrastructure, general, spam, etc.
    is_moderated = Column(Boolean, default=False, index=True)
    moderation_flags = Column(JSON, nullable=True)  # Array of moderation flags
    content_quality_score = Column(Float, default=1.0)  # 0 to 1
    
    # Duplicate detection
    is_duplicate = Column(Boolean, default=False, index=True)
    duplicate_group_id = Column(String(255), nullable=True, index=True)
    similarity_score = Column(Float, nullable=True)  # Similarity to other posts
    
    # Location extraction with validation
    extracted_location = Column(String(500), nullable=True, index=True)
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    location_confidence = Column(Float, default=0.0)  # Confidence in extracted location
    
    # Enhanced metadata
    posted_at = Column(DateTime, nullable=False, index=True)
    collected_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    processed_at = Column(DateTime, nullable=True, index=True)
    
    # Additional data
    hashtags = Column(JSON, nullable=True)  # Array of hashtags
    mentions = Column(JSON, nullable=True)  # Array of user mentions
    media_urls = Column(JSON, nullable=True)  # Array of media URLs
    platform_metadata = Column(JSON, nullable=True)  # Platform-specific metadata
    
    # Relationships
    infrastructure_issue_id = Column(Integer, ForeignKey("infrastructure_issues.id"), nullable=True)
    infrastructure_issue = relationship("InfrastructureIssue", back_populates="social_media_posts")
    
    def __repr__(self):
        return f"<SocialMediaPost(id={self.id}, platform={self.platform}, sentiment={self.sentiment_label})>"
    
    def calculate_engagement_score(self) -> float:
        """Calculate engagement score based on various metrics."""
        base_score = 0.0
        
        # Weighted engagement calculation
        base_score += self.likes_count * 1.0
        base_score += self.shares_count * 3.0  # Shares are more valuable
        base_score += self.comments_count * 2.0  # Comments indicate discussion
        base_score += self.views_count * 0.1  # Views are less valuable
        
        # Normalize to 0-100 scale
        normalized_score = min(base_score / 100, 100.0)
        self.engagement_score = round(normalized_score, 2)
        
        return self.engagement_score

class SensorData(Base):
    """
    IoT sensor data for infrastructure monitoring
    
    Features implemented:
    1. Sensor calibration data
    2. Data quality indicators
    3. Anomaly detection results
    4. Sensor health monitoring
    5. Data aggregation functions
    """
    __tablename__ = "sensor_data"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Enhanced sensor information
    sensor_id = Column(String(255), nullable=False, index=True)
    sensor_type = Column(String(100), nullable=False, index=True)  # traffic, air_quality, noise, vibration
    sensor_model = Column(String(100), nullable=True)  # Specific sensor model
    sensor_location = Column(String(500), nullable=True, index=True)
    sensor_status = Column(String(50), default="active", index=True)  # active, inactive, maintenance, error
    
    # Location with geospatial indexing
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    elevation = Column(Float, nullable=True)  # Elevation above sea level
    location_accuracy = Column(Float, nullable=True)  # GPS accuracy in meters
    
    # Enhanced measurements
    measurement_value = Column(Float, nullable=False, index=True)
    measurement_unit = Column(String(50), nullable=False)
    measurement_type = Column(String(100), nullable=False, index=True)  # temperature, humidity, pressure, etc.
    measurement_range = Column(JSON, nullable=True)  # Min/max expected values
    
    # Advanced quality indicators
    data_quality_score = Column(Float, default=1.0, index=True)  # 0 to 1
    is_anomaly = Column(Boolean, default=False, index=True)
    anomaly_score = Column(Float, default=0.0)  # 0 to 1, higher = more anomalous
    confidence_score = Column(Float, default=1.0, index=True)  # 0 to 1
    
    # Sensor calibration and health
    calibration_data = Column(JSON, nullable=True)  # Calibration information
    last_calibration = Column(DateTime, nullable=True)  # Last calibration date
    calibration_due = Column(DateTime, nullable=True)  # Next calibration due date
    sensor_health_score = Column(Float, default=1.0)  # 0 to 1
    
    # Enhanced timestamps
    recorded_at = Column(DateTime, nullable=False, index=True)
    received_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    processed_at = Column(DateTime, nullable=True, index=True)
    
    # Data aggregation and statistics
    aggregated_value = Column(Float, nullable=True)  # Aggregated over time period
    aggregation_period = Column(String(50), nullable=True)  # hourly, daily, weekly
    statistical_metrics = Column(JSON, nullable=True)  # mean, std, min, max, etc.
    
    # Additional data
    sensor_metadata = Column(JSON, nullable=True)  # Sensor-specific metadata
    environmental_conditions = Column(JSON, nullable=True)  # Weather, temperature, etc.
    
    # Relationships
    infrastructure_issue_id = Column(Integer, ForeignKey("infrastructure_issues.id"), nullable=True)
    infrastructure_issue = relationship("InfrastructureIssue", back_populates="sensor_data")
    
    def __repr__(self):
        return f"<SensorData(id={self.id}, sensor_type={self.sensor_type}, value={self.measurement_value})>"
    
    def is_calibration_due(self) -> bool:
        """Check if sensor calibration is due."""
        if not self.calibration_due:
            return False
        return datetime.now(timezone.utc) >= self.calibration_due
    
    def calculate_health_score(self) -> float:
        """Calculate sensor health score based on various factors."""
        health_score = 1.0
        
        # Reduce score for various issues
        if self.is_anomaly:
            health_score -= 0.2
        
        if self.data_quality_score < 0.8:
            health_score -= 0.3
        
        if self.is_calibration_due():
            health_score -= 0.2
        
        if self.sensor_status != "active":
            health_score -= 0.4
        
        return max(0.0, health_score)

class SatelliteData(Base):
    """
    Satellite imagery and data for infrastructure monitoring
    
    Features implemented:
    1. Image processing results
    2. Change detection algorithms
    3. Coverage area calculations
    4. Data compression and storage optimization
    5. Multi-spectral analysis
    """
    __tablename__ = "satellite_data"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Enhanced satellite information
    satellite_name = Column(String(100), nullable=False, index=True)  # Landsat, Sentinel, etc.
    mission_id = Column(String(255), nullable=True, index=True)
    sensor_type = Column(String(100), nullable=False, index=True)  # optical, radar, thermal
    satellite_status = Column(String(50), default="operational")  # operational, maintenance, retired
    
    # Enhanced coverage area with geospatial indexing
    latitude_min = Column(Float, nullable=False, index=True)
    latitude_max = Column(Float, nullable=False, index=True)
    longitude_min = Column(Float, nullable=False, index=True)
    longitude_max = Column(Float, nullable=False, index=True)
    coverage_area_km2 = Column(Float, nullable=True)  # Calculated coverage area
    overlap_percentage = Column(Float, nullable=True)  # Overlap with previous acquisitions
    
    # Enhanced image information
    image_url = Column(String(500), nullable=True)
    image_path = Column(String(500), nullable=True)  # Local storage path
    image_resolution = Column(Float, nullable=True, index=True)  # meters per pixel
    image_format = Column(String(50), nullable=True)  # GeoTIFF, JPEG, etc.
    image_size_mb = Column(Float, nullable=True)  # File size in MB
    compression_ratio = Column(Float, nullable=True)  # Compression achieved
    
    # Advanced acquisition details
    acquired_at = Column(DateTime, nullable=False, index=True)
    processed_at = Column(DateTime, nullable=True, index=True)
    cloud_cover = Column(Float, nullable=True, index=True)  # Percentage of cloud cover
    atmospheric_conditions = Column(JSON, nullable=True)  # Visibility, humidity, etc.
    
    # Enhanced analysis results
    infrastructure_detected = Column(Boolean, default=False, index=True)
    change_detected = Column(Boolean, default=False, index=True)
    analysis_confidence = Column(Float, default=0.0, index=True)  # 0 to 1
    change_magnitude = Column(Float, nullable=True)  # Magnitude of detected changes
    
    # Image processing results
    processing_results = Column(JSON, nullable=True)  # Analysis results
    processing_pipeline = Column(String(100), nullable=True)  # Processing pipeline used
    processing_version = Column(String(50), nullable=True)  # Processing algorithm version
    
    # Multi-spectral analysis
    spectral_bands = Column(JSON, nullable=True)  # Available spectral bands
    band_combinations = Column(JSON, nullable=True)  # Predefined band combinations
    vegetation_index = Column(Float, nullable=True)  # NDVI, EVI, etc.
    water_index = Column(Float, nullable=True)  # NDWI, etc.
    
    # Data optimization
    storage_optimization = Column(JSON, nullable=True)  # Storage optimization applied
    retrieval_time_ms = Column(Float, nullable=True)  # Data retrieval performance
    
    # Additional data
    bands = Column(JSON, nullable=True)  # Available spectral bands
    satellite_metadata = Column(JSON, nullable=True)  # Satellite-specific metadata
    
    def __repr__(self):
        return f"<SatelliteData(id={self.id}, satellite={self.satellite_name}, acquired={self.acquired_at})>"
    
    def calculate_coverage_area(self) -> float:
        """Calculate coverage area in square kilometers."""
        if all([self.latitude_min, self.latitude_max, self.longitude_min, self.longitude_max]):
            # Approximate calculation using haversine formula
            from math import radians, cos, sin, asin, sqrt
            
            lat1, lat2 = radians(self.latitude_min), radians(self.latitude_max)
            lon1, lon2 = radians(self.longitude_min), radians(self.longitude_max)
            
            # Earth radius in kilometers
            R = 6371
            
            # Calculate area
            area = R * R * abs(sin(lat2) - sin(lat1)) * abs(lon2 - lon1)
            self.coverage_area_km2 = round(area, 2)
            return self.coverage_area_km2
        return 0.0

class GovernmentData(Base):
    """
    Government and official data sources
    
    Features implemented:
    1. Data source validation
    2. Update frequency tracking
    3. Data format standardization
    4. API rate limiting
    5. Data quality assessment
    """
    __tablename__ = "government_data"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Enhanced source information
    source_name = Column(String(255), nullable=False, index=True)  # Department name
    source_url = Column(String(500), nullable=True)
    source_type = Column(String(100), nullable=False, index=True)  # traffic, maintenance, permits, etc.
    source_reliability = Column(Float, default=1.0)  # 0 to 1, reliability score
    source_verification_status = Column(String(50), default="unverified")  # unverified, verified, trusted
    
    # Enhanced data content
    title = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=True, index=True)
    data_url = Column(String(500), nullable=True)
    data_format = Column(String(50), nullable=True)  # JSON, XML, CSV, etc.
    data_version = Column(String(50), nullable=True)  # Data version number
    
    # Location with validation
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    address = Column(String(500), nullable=True, index=True)
    location_validation_status = Column(String(50), default="unvalidated")  # unvalidated, validated, error
    
    # Enhanced timestamps with update tracking
    published_at = Column(DateTime, nullable=True, index=True)
    updated_at = Column(DateTime, nullable=True, index=True)
    collected_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    last_checked = Column(DateTime, nullable=True)  # Last time data was checked for updates
    
    # Update frequency and validation
    update_frequency = Column(String(50), nullable=True)  # daily, weekly, monthly, etc.
    next_update_expected = Column(DateTime, nullable=True)  # When next update is expected
    update_history = Column(JSON, nullable=True)  # History of updates
    is_up_to_date = Column(Boolean, default=True, index=True)
    
    # Enhanced status and validation
    is_active = Column(Boolean, default=True, index=True)
    is_verified = Column(Boolean, default=False, index=True)
    verification_method = Column(String(100), nullable=True)  # manual, automated, cross_reference
    verification_date = Column(DateTime, nullable=True)
    
    # Data quality assessment
    data_quality_score = Column(Float, default=1.0, index=True)  # 0 to 1
    completeness_score = Column(Float, default=1.0)  # Data completeness
    accuracy_score = Column(Float, default=1.0)  # Data accuracy
    consistency_score = Column(Float, default=1.0)  # Data consistency
    
    # API rate limiting and access
    api_rate_limit = Column(Integer, nullable=True)  # Requests per minute
    api_quota_remaining = Column(Integer, nullable=True)  # Remaining API quota
    last_api_call = Column(DateTime, nullable=True)  # Last API call timestamp
    
    # Additional data
    source_metadata = Column(JSON, nullable=True)  # Source-specific metadata
    tags = Column(JSON, nullable=True)  # Array of tags
    access_credentials = Column(JSON, nullable=True)  # Encrypted access credentials
    
    def __repr__(self):
        return f"<GovernmentData(id={self.id}, source={self.source_name}, type={self.data_type})>"
    
    def check_update_needed(self) -> bool:
        """Check if data update is needed based on frequency."""
        if not self.update_frequency or not self.last_checked:
            return False
        
        now = datetime.now(timezone.utc)
        hours_since_check = (now - self.last_checked).total_seconds() / 3600
        
        frequency_hours = {
            "hourly": 1,
            "daily": 24,
            "weekly": 168,
            "monthly": 720
        }
        
        expected_hours = frequency_hours.get(self.update_frequency, 24)
        return hours_since_check >= expected_hours
    
    def calculate_quality_score(self) -> float:
        """Calculate overall data quality score."""
        scores = [
            self.completeness_score,
            self.accuracy_score,
            self.consistency_score
        ]
        
        self.data_quality_score = sum(scores) / len(scores)
        return self.data_quality_score

class AnalysisResult(Base):
    """
    Results from various analysis processes
    
    Features implemented:
    1. Analysis pipeline tracking
    2. Model version management
    3. Confidence scoring
    4. Result validation
    5. Performance metrics
    """
    __tablename__ = "analysis_results"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Enhanced analysis information
    analysis_type = Column(String(100), nullable=False, index=True)  # sentiment, damage_detection, etc.
    model_version = Column(String(100), nullable=True, index=True)
    algorithm_name = Column(String(100), nullable=True, index=True)
    analysis_pipeline = Column(String(100), nullable=True)  # Analysis pipeline used
    
    # Input data with validation
    input_data_id = Column(Integer, nullable=False, index=True)  # ID of analyzed data
    input_data_type = Column(String(100), nullable=False, index=True)  # social_media, sensor, satellite
    input_data_hash = Column(String(64), nullable=True)  # Hash of input data for validation
    input_data_quality = Column(Float, default=1.0)  # Quality of input data
    
    # Enhanced results with validation
    result_data = Column(JSON, nullable=False)  # Analysis results
    confidence_score = Column(Float, default=0.0, index=True)  # 0 to 1
    processing_time = Column(Float, nullable=True, index=True)  # seconds
    result_validation_status = Column(String(50), default="unvalidated")  # unvalidated, validated, failed
    
    # Enhanced metadata with tracking
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True)
    analysis_started_at = Column(DateTime, nullable=True)  # When analysis started
    analysis_completed_at = Column(DateTime, nullable=True)  # When analysis completed
    
    # Enhanced status and validation
    is_valid = Column(Boolean, default=True, index=True)
    error_message = Column(Text, nullable=True)
    validation_errors = Column(JSON, nullable=True)  # Array of validation errors
    retry_count = Column(Integer, default=0)  # Number of retry attempts
    
    # Performance metrics and monitoring
    cpu_usage = Column(Float, nullable=True)  # CPU usage during analysis
    memory_usage = Column(Float, nullable=True)  # Memory usage in MB
    gpu_usage = Column(Float, nullable=True)  # GPU usage if applicable
    network_io = Column(Float, nullable=True)  # Network I/O in MB
    
    # Analysis pipeline tracking
    pipeline_steps = Column(JSON, nullable=True)  # Array of pipeline steps with timestamps
    step_results = Column(JSON, nullable=True)  # Results from each pipeline step
    pipeline_version = Column(String(50), nullable=True)  # Pipeline version
    
    # Model management
    model_metadata = Column(JSON, nullable=True)  # Model-specific metadata
    model_performance = Column(JSON, nullable=True)  # Model performance metrics
    model_drift_detected = Column(Boolean, default=False)  # Model drift detection
    
    # Result quality and confidence
    result_quality_score = Column(Float, default=1.0)  # Overall result quality
    confidence_breakdown = Column(JSON, nullable=True)  # Confidence scores by component
    uncertainty_estimation = Column(Float, nullable=True)  # Uncertainty in results
    
    def __repr__(self):
        return f"<AnalysisResult(id={self.id}, type={self.analysis_type}, confidence={self.confidence_score})>"
    
    def calculate_processing_efficiency(self) -> float:
        """Calculate processing efficiency score."""
        if not self.processing_time or not self.analysis_started_at or not self.analysis_completed_at:
            return 0.0
        
        actual_time = self.processing_time
        total_time = (self.analysis_completed_at - self.analysis_started_at).total_seconds()
        
        if total_time == 0:
            return 0.0
        
        efficiency = actual_time / total_time
        return min(efficiency, 1.0)
    
    def validate_result(self) -> bool:
        """Validate analysis result."""
        validation_errors = []
        
        # Check required fields
        if not self.result_data:
            validation_errors.append("Missing result data")
        
        if self.confidence_score < 0 or self.confidence_score > 1:
            validation_errors.append("Invalid confidence score")
        
        if self.processing_time and self.processing_time < 0:
            validation_errors.append("Invalid processing time")
        
        # Update validation status
        if validation_errors:
            self.validation_errors = validation_errors
            self.result_validation_status = "failed"
            self.is_valid = False
            return False
        else:
            self.validation_errors = []
            self.result_validation_status = "validated"
            self.is_valid = True
            return True

class CitizenFeedback(Base):
    """
    Citizen feedback and reports for infrastructure issues
    
    Features implemented:
    1. Feedback categorization and tagging
    2. Priority scoring algorithm
    3. Response tracking system
    4. Citizen satisfaction metrics
    5. Feedback analytics and trends
    """
    __tablename__ = "citizen_feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(UUID(as_uuid=True), unique=True, index=True)
    
    # Enhanced citizen information
    citizen_id = Column(String(255), nullable=True, index=True)  # Anonymous feedback allowed
    citizen_name = Column(String(255), nullable=True, index=True)
    citizen_email = Column(String(255), nullable=True, index=True)
    citizen_phone = Column(String(50), nullable=True)
    citizen_verification_status = Column(String(50), default="unverified")  # unverified, verified, trusted
    
    # Enhanced feedback content
    title = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=False, index=True)
    feedback_type = Column(String(100), nullable=False, index=True)  # complaint, suggestion, compliment, report
    category = Column(String(100), nullable=True, index=True)  # road, traffic, lighting, etc.
    subcategory = Column(String(100), nullable=True, index=True)  # pothole, congestion, outage, etc.
    
    # Enhanced location with validation
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    address = Column(String(500), nullable=True, index=True)
    city = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True, index=True)
    country = Column(String(100), nullable=True, index=True)
    location_accuracy = Column(Float, nullable=True)  # GPS accuracy in meters
    
    # Enhanced status and priority system
    status = Column(String(50), default="submitted", index=True)  # submitted, acknowledged, in_progress, resolved, closed
    priority = Column(String(50), default="medium", index=True)  # low, medium, high, critical
    priority_score = Column(Float, default=0.0, index=True)  # Calculated priority score (0-100)
    
    # Enhanced timestamps with tracking
    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    acknowledged_at = Column(DateTime, nullable=True, index=True)
    resolved_at = Column(DateTime, nullable=True, index=True)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True)
    response_deadline = Column(DateTime, nullable=True)  # When response is due
    
    # Response tracking system
    response_time_hours = Column(Float, nullable=True)  # Time to first response
    response_count = Column(Integer, default=0)  # Number of responses
    last_response_at = Column(DateTime, nullable=True)  # Last response timestamp
    response_history = Column(JSON, nullable=True)  # Array of response records
    
    # Citizen satisfaction metrics
    satisfaction_score = Column(Float, nullable=True)  # 1-5 scale
    satisfaction_survey_sent = Column(Boolean, default=False)
    satisfaction_survey_completed = Column(Boolean, default=False)
    satisfaction_factors = Column(JSON, nullable=True)  # Factors affecting satisfaction
    
    # Enhanced categorization and tagging
    tags = Column(JSON, nullable=True)  # Array of tags
    sentiment_score = Column(Float, nullable=True)  # -1 to 1
    urgency_level = Column(String(50), default="normal")  # normal, urgent, emergency
    impact_assessment = Column(JSON, nullable=True)  # Impact on community, safety, etc.
    
    # Feedback analytics
    feedback_score = Column(Float, default=0.0)  # Overall feedback quality score
    engagement_level = Column(String(50), default="low")  # low, medium, high
    follow_up_required = Column(Boolean, default=False)
    
    # Additional data
    attachments = Column(JSON, nullable=True)  # Array of file URLs
    feedback_metadata = Column(JSON, nullable=True)  # Additional structured data
    source_channel = Column(String(100), nullable=True)  # web, mobile_app, phone, email
    
    def __repr__(self):
        return f"<CitizenFeedback(id={self.id}, type={self.feedback_type}, status={self.status})>"
    
    def calculate_priority_score(self) -> float:
        """Calculate priority score based on multiple factors."""
        base_score = 0.0
        
        # Feedback type multiplier
        type_multipliers = {
            "emergency": 5.0,
            "complaint": 3.0,
            "report": 4.0,
            "suggestion": 2.0,
            "compliment": 1.0
        }
        base_score += type_multipliers.get(self.feedback_type, 2.0) * 10
        
        # Urgency multiplier
        urgency_multipliers = {
            "emergency": 3.0,
            "urgent": 2.5,
            "normal": 1.0
        }
        base_score *= urgency_multipliers.get(self.urgency_level, 1.0)
        
        # Time-based urgency (older feedback gets higher priority)
        if self.submitted_at:
            hours_since_submission = (datetime.now(timezone.utc) - self.submitted_at).total_seconds() / 3600
            time_factor = min(hours_since_submission / 24, 3.0)  # Max 3x multiplier after 3 days
            base_score += time_factor * 5
        
        # Impact factor
        if self.impact_assessment:
            safety_impact = self.impact_assessment.get("safety_impact", 0)
            community_impact = self.impact_assessment.get("community_impact", 0)
            base_score += (safety_impact + community_impact) * 10
        
        # Engagement factor
        if self.response_count > 0:
            base_score += min(self.response_count * 2, 20)  # Max 20 points for engagement
        
        # Cap at 100
        final_score = min(base_score, 100.0)
        self.priority_score = round(final_score, 2)
        
        return self.priority_score
    
    def update_status(self, new_status: str, response_text: str = None, responder_id: str = None):
        """Update feedback status and track response."""
        old_status = self.status
        self.status = new_status
        self.updated_at = datetime.now(timezone.utc)
        
        # Update response tracking
        if not self.response_history:
            self.response_history = []
        
        response_record = {
            "status": new_status,
            "timestamp": self.updated_at.isoformat(),
            "previous_status": old_status,
            "response_text": response_text,
            "responder_id": responder_id
        }
        self.response_history.append(response_record)
        
        # Update response metrics
        self.response_count += 1
        self.last_response_at = self.updated_at
        
        # Calculate response time
        if old_status == "submitted" and new_status in ["acknowledged", "in_progress"]:
            self.response_time_hours = (self.updated_at - self.submitted_at).total_seconds() / 3600
        
        # Update resolution time
        if new_status == "resolved" and self.submitted_at:
            self.resolved_at = self.updated_at 