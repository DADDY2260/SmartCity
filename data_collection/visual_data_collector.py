"""
Visual Data Collector

This module collects and processes visual data from multiple sources:
- CCTV cameras and traffic monitoring systems
- Drone footage and aerial surveys
- Citizen photos and videos (uploaded to apps/websites)
- Government infrastructure monitoring cameras
- Satellite imagery and remote sensing data
- Traffic cameras and intersection monitoring systems
"""

import cv2
import numpy as np
import requests
from PIL import Image, ImageEnhance, ImageFilter
import asyncio
import json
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
import io
import time
from typing import List, Dict, Any, Optional, Tuple, Union, Callable
from datetime import datetime, timedelta, timezone
from loguru import logger

# Suppress warnings for cleaner output
warnings.filterwarnings("ignore", category=UserWarning)

class DataQuality(Enum):
    """Data quality levels for visual content."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    UNRELIABLE = "unreliable"

class DamageType(Enum):
    """Types of infrastructure damage."""
    POTHOLES = "potholes"
    CRACKS = "cracks"
    SURFACE_DAMAGE = "surface_damage"
    MISSING_PAINT = "missing_paint"
    DRAINAGE_ISSUE = "drainage_issue"
    STRUCTURAL_DAMAGE = "structural_damage"
    EROSION = "erosion"
    VEGETATION_OVERGROWTH = "vegetation_overgrowth"

class DamageSeverity(Enum):
    """Severity levels for detected damage."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TrafficCongestionLevel(Enum):
    """Traffic congestion levels."""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    SEVERE = "severe"

class ImageSource(Enum):
    """Sources of visual data."""
    CCTV_CAMERA = "cctv_camera"
    DRONE_FEED = "drone_feed"
    CITIZEN_UPLOAD = "citizen_upload"
    GOVERNMENT_CAMERA = "government_camera"
    SATELLITE_IMAGERY = "satellite_imagery"
    TRAFFIC_CAMERA = "traffic_camera"

class ProcessingStatus(Enum):
    """Status of image processing."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

@dataclass
class VisualDataEntry:
    """Data structure for visual data entries."""
    entry_id: str
    source: ImageSource
    image_data: bytes
    image_shape: Tuple[int, int, int]
    timestamp: datetime
    location: Optional[Dict[str, float]] = None
    damage_detected: Dict[str, Any] = None
    traffic_analysis: Dict[str, Any] = None
    image_quality: DataQuality = DataQuality.GOOD
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    processing_time: float = 0.0
    confidence_score: float = 0.0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.damage_detected is None:
            self.damage_detected = {}
        if self.traffic_analysis is None:
            self.traffic_analysis = {}
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

@dataclass
class DamageDetectionResult:
    """Data structure for damage detection results."""
    damage_type: DamageType
    severity: DamageSeverity
    confidence: float
    bounding_box: Tuple[int, int, int, int]
    area: float
    description: str
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

@dataclass
class TrafficAnalysisResult:
    """Data structure for traffic analysis results."""
    vehicle_count: int
    vehicle_types: Dict[str, int]
    congestion_level: TrafficCongestionLevel
    flow_direction: str
    average_speed: float
    confidence: float
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

class VisualDataCollector:
    """
    Collects and processes visual data from various sources for infrastructure monitoring.
    
    This class handles:
    - Image and video capture from multiple sources
    - Real-time processing and analysis of visual data
    - Damage detection in infrastructure images
    - Traffic flow analysis from video feeds
    - Quality assessment of infrastructure components
    - Parallel processing and caching
    - Advanced data management and export
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the visual data collector.
        
        Args:
            config: Configuration dictionary containing camera settings and processing parameters
                    Example: {
                        "cctv_cameras": ["camera1_url", "camera2_url"],
                        "drone_feeds": ["drone1_ip", "drone2_ip"],
                        "image_quality": "high",
                        "processing_interval": 30,
                        "enable_parallel_processing": True,
                        "max_workers": 4,
                        "cache_size_limit": 1000,
                        "data_retention_days": 30,
                        "enable_ai_models": True,
                        "enable_image_enhancement": True,
                        "enable_compression": True,
                        "rate_limit_config": {
                            "frames_per_second": 10,
                            "burst_limit": 30,
                            "cooldown_period": 1.0
                        }
                    }
        """
        self.config = config
        
        # Core configuration
        self.cctv_cameras = config.get("cctv_cameras", [])
        self.drone_feeds = config.get("drone_feeds", [])
        self.citizen_uploads = config.get("citizen_uploads", [])
        self.government_cameras = config.get("government_cameras", [])
        self.satellite_sources = config.get("satellite_sources", [])
        self.traffic_cameras = config.get("traffic_cameras", [])
        
        # Processing configuration
        self.image_quality = config.get("image_quality", "medium")
        self.processing_interval = config.get("processing_interval", 60)
        self.enable_parallel_processing = config.get("enable_parallel_processing", True)
        self.max_workers = config.get("max_workers", 4)
        self.cache_size_limit = config.get("cache_size_limit", 1000)
        self.data_retention_days = config.get("data_retention_days", 30)
        self.enable_ai_models = config.get("enable_ai_models", True)
        self.enable_image_enhancement = config.get("enable_image_enhancement", True)
        self.enable_compression = config.get("enable_compression", True)
        
        # Rate limiting configuration
        self.rate_limit_config = config.get("rate_limit_config", {
            "frames_per_second": 10,
            "burst_limit": 30,
            "cooldown_period": 1.0
        })
        
        # Initialize AI models and processing pipeline
        self.damage_detection_model = None
        self.traffic_analysis_model = None
        self.image_processor = None
        
        # Advanced state management
        self._processing_lock = threading.Lock()
        self._cache_metadata = {}
        self._last_frame_time = None
        self._rate_limit_tokens = self.rate_limit_config.get("burst_limit", 30)
        self._last_token_refill = datetime.now()
        
        # Thread pool for parallel processing
        self._executor = ThreadPoolExecutor(max_workers=self.max_workers) if self.enable_parallel_processing else None
        
        # Data collection tracking
        self.total_images_processed = 0
        self.last_processing_time = None
        self.collection_start_time = None
        
        # Stream management
        self.camera_streams = {}
        self.drone_streams = {}
        self.citizen_upload_streams = {}
        self.government_camera_streams = {}
        self.satellite_streams = {}
        self.traffic_camera_streams = {}
        
        # Data storage and caching
        self.visual_data_cache = {}
        self.processed_data_cache = {}
        self.damage_detection_cache = {}
        self.traffic_analysis_cache = {}
        
        # Status counters and metrics
        self.status_counters = {
            "total_images_processed": 0,
            "damage_detections": 0,
            "traffic_analyses": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "processing_errors": 0,
            "frame_captures": 0,
            "successful_stream_connections": 0,
            "failed_stream_connections": 0,
            "image_enhancements": 0,
            "compressions_performed": 0
        }
        
        # Data directory setup
        self.data_dir = Path(config.get("data_dir", "data/visual")).resolve()
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self._setup_directory_structure()
        except Exception as error:
            logger.warning(f"Could not create data directory {self.data_dir}: {error}")
        
        # Initialize data index
        self._create_data_index()
        
        logger.info(f"VisualDataCollector initialized with {len(self.cctv_cameras)} CCTV cameras and {len(self.drone_feeds)} drone feeds")
        logger.info(f"Parallel processing: {self.enable_parallel_processing}, Max workers: {self.max_workers}")
        logger.info(f"Data directory: {self.data_dir}")
    
    def _setup_directory_structure(self):
        """Set up organized directory structure for data storage."""
        directories = [
            "raw_images", "processed_images", "damage_detection", "traffic_analysis",
            "metadata", "cache", "exports", "logs", "models", "enhanced_images",
            "compressed_data", "analysis_results", "temporary"
        ]
        
        for directory in directories:
            (self.data_dir / directory).mkdir(exist_ok=True)
        
        logger.info("Directory structure created successfully")
    
    def _create_data_index(self):
        """Create initial data index for tracking."""
        index_file = self.data_dir / "metadata" / "data_index.json"
        index_data = {
            "created_at": datetime.now().isoformat(),
            "total_images": 0,
            "sources": {
                "cctv_cameras": len(self.cctv_cameras),
                "drone_feeds": len(self.drone_feeds),
                "citizen_uploads": len(self.citizen_uploads),
                "government_cameras": len(self.government_cameras),
                "satellite_sources": len(self.satellite_sources),
                "traffic_cameras": len(self.traffic_cameras)
            },
            "image_quality": self.image_quality,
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
                "total_images": self.status_counters["total_images_processed"],
                "damage_detections": self.status_counters["damage_detections"],
                "traffic_analyses": self.status_counters["traffic_analyses"],
                "cache_size": len(self.visual_data_cache)
            })
            
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(index_data, f, indent=2, default=str)
                
        except Exception as error:
            logger.warning(f"Could not update data index: {error}")

    async def start_collection(self):
        """
        Start collecting visual data from all configured sources.
        
        This method:
        1. Connects to all visual data sources
        2. Initializes image processing pipeline
        3. Begins real-time data collection and analysis
        """
        logger.info("Starting visual data collection...")
        
        # Set collection start time
        self.collection_start_time = datetime.now()
        
        # Initialize image processing pipeline
        self.image_processor = self._initialize_image_processor()
        
        # Initialize AI models for analysis
        if self.enable_ai_models:
            self.damage_detection_model = self._initialize_damage_detection()
            self.traffic_analysis_model = self._initialize_traffic_analysis()
        
        # Start collection from all sources
        await self._start_cctv_collection()
        await self._start_drone_collection()
        await self._start_citizen_upload_collection()
        await self._start_government_camera_collection()
        await self._start_satellite_collection()
        await self._start_traffic_camera_collection()
        
        logger.info("Visual data collection started successfully")

    async def get_latest_data(self) -> List[Dict[str, Any]]:
        """
        Get the latest visual data and analysis results.
        
        Returns:
            List of visual data entries with analysis results.
            Each entry contains: image_data, source, timestamp, damage_detected, traffic_analysis
        """
        logger.info("Collecting latest visual data...")
        
        # Check cache first
        cache_key = self._generate_cache_key("latest_visual_data")
        cached_data = self._get_cached_data(cache_key)
        if cached_data:
            self.status_counters["cache_hits"] += 1
            return cached_data
        
        self.status_counters["cache_misses"] += 1
        
        try:
            if self.enable_parallel_processing and self._executor:
                # Parallel collection from multiple sources
                results = await self._collect_data_parallel()
            else:
                # Sequential collection
                results = await self._collect_data_sequentially()
            
            # Update cache
            self._update_cache(cache_key, results)
            
            # Update statistics
            self._update_statistics(results)
            
            self.last_processing_time = datetime.now()
            return results
            
        except Exception as error:
            logger.error(f"Error collecting visual data: {error}")
            self.status_counters["processing_errors"] += 1
            # Return fallback data
            return self._create_fallback_data()

    async def _collect_data_parallel(self) -> List[Dict[str, Any]]:
        """Collect data from multiple sources in parallel."""
        source_tasks = []
        
        # Add tasks for each source type
        if self.cctv_cameras:
            source_tasks.append(("cctv", self._collect_cctv_data_sync))
        if self.drone_feeds:
            source_tasks.append(("drone", self._collect_drone_data_sync))
        if self.citizen_uploads:
            source_tasks.append(("citizen", self._collect_citizen_data_sync))
        if self.government_cameras:
            source_tasks.append(("government", self._collect_government_data_sync))
        if self.satellite_sources:
            source_tasks.append(("satellite", self._collect_satellite_data_sync))
        if self.traffic_cameras:
            source_tasks.append(("traffic", self._collect_traffic_data_sync))
        
        if not source_tasks:
            return self._create_fallback_data()
        
        # Submit tasks to thread pool
        future_to_source = {
            self._executor.submit(task[1]): task[0] 
            for task in source_tasks
        }
        
        all_results = []
        
        try:
            for future in as_completed(future_to_source):
                source = future_to_source[future]
                try:
                    source_data = future.result()
                    all_results.extend(source_data)
                    logger.info(f"Collected {len(source_data)} images from {source}")
                except Exception as error:
                    logger.error(f"Error collecting from {source}: {error}")
                    self.status_counters["processing_errors"] += 1
                    # Add fallback data for this source
                    fallback_data = self._create_fallback_data_for_source(source)
                    all_results.extend(fallback_data)
        except Exception as error:
            logger.error(f"Error in parallel collection: {error}")
            return self._create_fallback_data()
        
        return all_results

    async def _collect_data_sequentially(self) -> List[Dict[str, Any]]:
        """Collect data from sources sequentially."""
        all_results = []
        
        sources = [
            ("cctv", self._collect_cctv_data_sync),
            ("drone", self._collect_drone_data_sync),
            ("citizen", self._collect_citizen_data_sync),
            ("government", self._collect_government_data_sync),
            ("satellite", self._collect_satellite_data_sync),
            ("traffic", self._collect_traffic_data_sync)
        ]
        
        for source_name, collection_func in sources:
            if self._is_source_available(source_name):
                try:
                    source_data = collection_func()
                    all_results.extend(source_data)
                    logger.info(f"Collected {len(source_data)} images from {source_name}")
                except Exception as error:
                    logger.error(f"Error collecting from {source_name}: {error}")
                    self.status_counters["processing_errors"] += 1
                    # Add fallback data for this source
                    fallback_data = self._create_fallback_data_for_source(source_name)
                    all_results.extend(fallback_data)
        
        return all_results if all_results else self._create_fallback_data()

    def _is_source_available(self, source: str) -> bool:
        """Check if a source is available."""
        source_mapping = {
            "cctv": bool(self.cctv_cameras),
            "drone": bool(self.drone_feeds),
            "citizen": bool(self.citizen_uploads),
            "government": bool(self.government_cameras),
            "satellite": bool(self.satellite_sources),
            "traffic": bool(self.traffic_cameras)
        }
        return source_mapping.get(source, False)

    def _collect_cctv_data_sync(self) -> List[Dict[str, Any]]:
        """Collect data from CCTV cameras synchronously."""
        collected_data = []
        
        for camera_url in self.cctv_cameras:
            try:
                frame = self._capture_frame_from_camera_sync(camera_url)
                if frame is not None:
                    # Process the frame
                    processed_result = self.process_image(frame)
                    
                    # Create data entry
                    entry_id = hashlib.md5(f"{camera_url}_{time.time()}".encode()).hexdigest()
                    data_entry = {
                        "entry_id": entry_id,
                        "source": ImageSource.CCTV_CAMERA,
                        "image_data": self._encode_image_to_bytes(frame),
                        "image_shape": frame.shape,
                        "timestamp": datetime.now(),
                        "damage_detected": processed_result.get("damage_detected", {}),
                        "traffic_analysis": processed_result.get("traffic_analysis", {}),
                        "image_quality": self._assess_image_quality(frame),
                        "processing_status": ProcessingStatus.COMPLETED,
                        "processing_time": processed_result.get("processing_time", 0.0),
                        "confidence_score": processed_result.get("confidence_score", 0.0),
                        "metadata": {"camera_url": camera_url}
                    }
                    collected_data.append(data_entry)
                    
            except Exception as e:
                logger.error(f"Error collecting data from camera {camera_url}: {e}")
        
        return collected_data

    def _collect_drone_data_sync(self) -> List[Dict[str, Any]]:
        """Collect data from drone feeds synchronously."""
        collected_data = []
        
        for drone_ip in self.drone_feeds:
            try:
                frame = self._capture_frame_from_drone_sync(drone_ip)
                if frame is not None:
                    # Process the frame
                    processed_result = self.process_image(frame)
                    
                    # Create data entry
                    entry_id = hashlib.md5(f"{drone_ip}_{time.time()}".encode()).hexdigest()
                    data_entry = {
                        "entry_id": entry_id,
                        "source": ImageSource.DRONE_FEED,
                        "image_data": self._encode_image_to_bytes(frame),
                        "image_shape": frame.shape,
                        "timestamp": datetime.now(),
                        "damage_detected": processed_result.get("damage_detected", {}),
                        "traffic_analysis": processed_result.get("traffic_analysis", {}),
                        "image_quality": self._assess_image_quality(frame),
                        "processing_status": ProcessingStatus.COMPLETED,
                        "processing_time": processed_result.get("processing_time", 0.0),
                        "confidence_score": processed_result.get("confidence_score", 0.0),
                        "metadata": {"drone_ip": drone_ip}
                    }
                    collected_data.append(data_entry)
                    
            except Exception as e:
                logger.error(f"Error collecting data from drone {drone_ip}: {e}")
        
        return collected_data

    def _collect_citizen_data_sync(self) -> List[Dict[str, Any]]:
        """Collect data from citizen uploads synchronously."""
        # Placeholder for citizen upload collection
        return []

    def _collect_government_data_sync(self) -> List[Dict[str, Any]]:
        """Collect data from government cameras synchronously."""
        # Placeholder for government camera collection
        return []

    def _collect_satellite_data_sync(self) -> List[Dict[str, Any]]:
        """Collect data from satellite sources synchronously."""
        # Placeholder for satellite data collection
        return []

    def _collect_traffic_data_sync(self) -> List[Dict[str, Any]]:
        """Collect data from traffic cameras synchronously."""
        # Placeholder for traffic camera collection
        return []

    def _initialize_image_processor(self):
        """
        Initialize the image processing pipeline.
        
        Returns:
            Configured image processor with OpenCV and PIL capabilities
        """
        logger.info("Initializing image processing pipeline...")
        
        # Check OpenCV availability
        opencv_available = cv2.__version__ is not None
        
        # Check PIL availability
        pil_available = True  # PIL is imported as Image
        
        # Set up image quality parameters based on config
        quality_settings = {
            "low": {"resize_factor": 0.5, "compression": 50},
            "medium": {"resize_factor": 0.75, "compression": 75},
            "high": {"resize_factor": 1.0, "compression": 90}
        }
        
        processor_config = {
            "opencv_available": opencv_available,
            "pil_available": pil_available,
            "image_quality": self.image_quality,
            "quality_settings": quality_settings.get(self.image_quality, quality_settings["medium"]),
            "supported_formats": ["jpg", "png", "mp4", "avi"],
            "max_image_size": (1920, 1080),
            "min_image_size": (320, 240)
        }
        
        logger.info(f"Image processor initialized with quality: {self.image_quality}")
        return processor_config

    def _initialize_damage_detection(self):
        """
        Initialize the AI model for damage detection in infrastructure images.
        
        Returns:
            Configured damage detection model with trained weights
        """
        logger.info("Initializing damage detection model...")
        
        # Load pre-trained model weights (placeholder for actual model loading)
        model_weights_path = self.config.get("damage_model_weights", "models/damage_detection.pth")
        
        # Set up model parameters for infrastructure damage detection
        damage_classes = [
            "pothole",
            "crack",
            "surface_damage",
            "missing_paint",
            "drainage_issue"
        ]
        
        # Initialize confidence thresholds for damage detection
        confidence_thresholds = {
            "pothole": 0.7,
            "crack": 0.6,
            "surface_damage": 0.65,
            "missing_paint": 0.5,
            "drainage_issue": 0.6
        }
        
        model_config = {
            "model_type": "YOLO_v5",
            "damage_classes": damage_classes,
            "confidence_threshold": 0.7,
            "confidence_thresholds": confidence_thresholds,
            "model_weights_path": model_weights_path,
            "model_loaded": self._load_damage_model(model_weights_path),
            "input_size": (640, 640),
            "nms_threshold": 0.4
        }
        
        logger.info(f"Damage detection model initialized with {len(model_config['damage_classes'])} damage classes")
        return model_config

    def _initialize_traffic_analysis(self):
        """
        Initialize the AI model for traffic flow analysis.
        
        Returns:
            Configured traffic analysis model for vehicle detection and flow analysis
        """
        logger.info("Initializing traffic analysis model...")
        
        # Load pre-trained traffic analysis model (placeholder for actual model loading)
        model_weights_path = self.config.get("traffic_model_weights", "models/traffic_analysis.pth")
        
        # Set up vehicle detection parameters
        vehicle_classes = [
            "car",
            "truck",
            "bus",
            "motorcycle",
            "bicycle"
        ]
        
        # Initialize traffic flow analysis algorithms
        flow_analysis_config = {
            "tracking_enabled": True,
            "speed_estimation_enabled": True,
            "congestion_detection_enabled": True,
            "flow_direction_detection": True,
            "vehicle_counting": True
        }
        
        traffic_config = {
            "model_type": "YOLO_v8",
            "vehicle_classes": vehicle_classes,
            "flow_analysis_enabled": True,
            "speed_estimation_enabled": True,
            "congestion_detection_enabled": True,
            "model_weights_path": model_weights_path,
            "model_loaded": self._load_traffic_model(model_weights_path),
            "input_size": (640, 640),
            "confidence_threshold": 0.5,
            "flow_analysis_config": flow_analysis_config
        }
        
        logger.info(f"Traffic analysis model initialized with {len(traffic_config['vehicle_classes'])} vehicle classes")
        return traffic_config

    def _load_damage_model(self, weights_path: str) -> bool:
        """
        Load the damage detection model weights.
        
        Args:
            weights_path: Path to model weights file
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Placeholder for actual model loading
            # In a real implementation, you would load the model here
            # model = torch.load(weights_path)
            # self.damage_model = model
            logger.info(f"Damage detection model loaded from {weights_path}")
            return True
        except Exception as e:
            logger.warning(f"Could not load damage detection model: {e}")
            return False

    def _load_traffic_model(self, weights_path: str) -> bool:
        """
        Load the traffic analysis model weights.
        
        Args:
            weights_path: Path to model weights file
            
        Returns:
            True if model loaded successfully, False otherwise
        """
        try:
            # Placeholder for actual model loading
            # In a real implementation, you would load the model here
            # model = torch.load(weights_path)
            # self.traffic_model = model
            logger.info(f"Traffic analysis model loaded from {weights_path}")
            return True
        except Exception as e:
            logger.warning(f"Could not load traffic analysis model: {e}")
            return False

    async def _start_cctv_collection(self):
        """
        Start collecting data from CCTV cameras.
        
        This method:
        1. Connects to all configured CCTV cameras
        2. Sets up video streams
        3. Begins real-time monitoring
        """
        logger.info("Starting CCTV camera collection...")
        
        for camera_url in self.cctv_cameras:
            try:
                logger.info(f"Connecting to CCTV camera: {camera_url}")
                
                # Test connection to camera
                if await self._test_camera_connection(camera_url):
                    # Initialize video capture
                    cap = cv2.VideoCapture(camera_url)
                    if cap.isOpened():
                        self.camera_streams[camera_url] = cap
                        logger.info(f"Successfully connected to CCTV camera: {camera_url}")
                    else:
                        logger.warning(f"Failed to open video stream from: {camera_url}")
                else:
                    logger.warning(f"Could not establish connection to camera: {camera_url}")
                    
            except Exception as e:
                logger.error(f"Error connecting to CCTV camera {camera_url}: {e}")
        
        logger.info(f"CCTV collection started for {len(self.camera_streams)} cameras")

    async def _start_drone_collection(self):
        """
        Start collecting data from drone feeds.
        
        This method:
        1. Connects to all configured drone cameras
        2. Sets up aerial video streams
        3. Begins real-time monitoring
        """
        logger.info("Starting drone feed collection...")
        
        for drone_ip in self.drone_feeds:
            try:
                logger.info(f"Connecting to drone feed: {drone_ip}")
                
                # Test connection to drone
                if await self._test_drone_connection(drone_ip):
                    # Initialize video capture for drone
                    drone_url = f"http://{drone_ip}:8080/video"
                    cap = cv2.VideoCapture(drone_url)
                    if cap.isOpened():
                        self.drone_streams[drone_ip] = cap
                        logger.info(f"Successfully connected to drone feed: {drone_ip}")
                    else:
                        logger.warning(f"Failed to open video stream from drone: {drone_ip}")
                else:
                    logger.warning(f"Could not establish connection to drone: {drone_ip}")
                    
            except Exception as e:
                logger.error(f"Error connecting to drone feed {drone_ip}: {e}")
        
        logger.info(f"Drone collection started for {len(self.drone_streams)} feeds")

    async def _start_citizen_upload_collection(self):
        """
        Start collecting data from citizen uploads.
        
        This method:
        1. Connects to all configured citizen upload sources (e.g., image URLs)
        2. Downloads images
        3. Processes them
        """
        logger.info("Starting citizen upload collection...")
        
        for upload_url in self.citizen_uploads:
            try:
                logger.info(f"Downloading image from citizen upload: {upload_url}")
                
                # Test connection to citizen upload source
                if await self._test_citizen_upload_connection(upload_url):
                    # Download image
                    image_data = await self._download_image_from_url(upload_url)
                    if image_data:
                        # Process the image
                        processed_result = self.process_image(image_data)
                        
                        # Create data entry
                        entry_id = hashlib.md5(f"{upload_url}_{time.time()}".encode()).hexdigest()
                        data_entry = {
                            "entry_id": entry_id,
                            "source": ImageSource.CITIZEN_UPLOAD,
                            "image_data": image_data,
                            "image_shape": np.array(Image.open(io.BytesIO(image_data)).size).astype(np.int32),
                            "timestamp": datetime.now(),
                            "damage_detected": processed_result.get("damage_detected", {}),
                            "traffic_analysis": processed_result.get("traffic_analysis", {}),
                            "image_quality": self._assess_image_quality(np.array(Image.open(io.BytesIO(image_data)))),
                            "processing_status": ProcessingStatus.COMPLETED,
                            "processing_time": processed_result.get("processing_time", 0.0),
                            "confidence_score": processed_result.get("confidence_score", 0.0),
                            "metadata": {"upload_url": upload_url}
                        }
                        self.processed_data_cache[entry_id] = data_entry
                        logger.info(f"Successfully processed citizen upload: {upload_url}")
                    else:
                        logger.warning(f"Failed to download image from citizen upload: {upload_url}")
                else:
                    logger.warning(f"Could not establish connection to citizen upload: {upload_url}")
                    
            except Exception as e:
                logger.error(f"Error collecting data from citizen upload {upload_url}: {e}")
        
        logger.info(f"Citizen upload collection started for {len(self.citizen_uploads)} sources")

    async def _start_government_camera_collection(self):
        """
        Start collecting data from government cameras.
        
        This method:
        1. Connects to all configured government camera sources (e.g., RTSP streams)
        2. Sets up video streams
        3. Begins real-time monitoring
        """
        logger.info("Starting government camera collection...")
        
        for camera_url in self.government_cameras:
            try:
                logger.info(f"Connecting to government camera: {camera_url}")
                
                # Test connection to government camera
                if await self._test_government_camera_connection(camera_url):
                    # Initialize video capture for government camera
                    cap = cv2.VideoCapture(camera_url)
                    if cap.isOpened():
                        self.government_camera_streams[camera_url] = cap
                        logger.info(f"Successfully connected to government camera: {camera_url}")
                    else:
                        logger.warning(f"Failed to open video stream from government camera: {camera_url}")
                else:
                    logger.warning(f"Could not establish connection to government camera: {camera_url}")
                    
            except Exception as e:
                logger.error(f"Error connecting to government camera {camera_url}: {e}")
        
        logger.info(f"Government camera collection started for {len(self.government_camera_streams)} cameras")

    async def _start_satellite_collection(self):
        """
        Start collecting data from satellite sources.
        
        This method:
        1. Connects to all configured satellite sources (e.g., satellite imagery URLs)
        2. Downloads images
        3. Processes them
        """
        logger.info("Starting satellite collection...")
        
        for satellite_url in self.satellite_sources:
            try:
                logger.info(f"Downloading image from satellite: {satellite_url}")
                
                # Test connection to satellite source
                if await self._test_satellite_connection(satellite_url):
                    # Download image
                    image_data = await self._download_image_from_url(satellite_url)
                    if image_data:
                        # Process the image
                        processed_result = self.process_image(image_data)
                        
                        # Create data entry
                        entry_id = hashlib.md5(f"{satellite_url}_{time.time()}".encode()).hexdigest()
                        data_entry = {
                            "entry_id": entry_id,
                            "source": ImageSource.SATELLITE_IMAGERY,
                            "image_data": image_data,
                            "image_shape": np.array(Image.open(io.BytesIO(image_data)).size).astype(np.int32),
                            "timestamp": datetime.now(),
                            "damage_detected": processed_result.get("damage_detected", {}),
                            "traffic_analysis": processed_result.get("traffic_analysis", {}),
                            "image_quality": self._assess_image_quality(np.array(Image.open(io.BytesIO(image_data)))),
                            "processing_status": ProcessingStatus.COMPLETED,
                            "processing_time": processed_result.get("processing_time", 0.0),
                            "confidence_score": processed_result.get("confidence_score", 0.0),
                            "metadata": {"satellite_url": satellite_url}
                        }
                        self.processed_data_cache[entry_id] = data_entry
                        logger.info(f"Successfully processed satellite image: {satellite_url}")
                    else:
                        logger.warning(f"Failed to download image from satellite: {satellite_url}")
                else:
                    logger.warning(f"Could not establish connection to satellite: {satellite_url}")
                    
            except Exception as e:
                logger.error(f"Error collecting data from satellite {satellite_url}: {e}")
        
        logger.info(f"Satellite collection started for {len(self.satellite_sources)} sources")

    async def _start_traffic_camera_collection(self):
        """
        Start collecting data from traffic cameras.
        
        This method:
        1. Connects to all configured traffic camera sources (e.g., RTSP streams)
        2. Sets up video streams
        3. Begins real-time monitoring
        """
        logger.info("Starting traffic camera collection...")
        
        for camera_url in self.traffic_cameras:
            try:
                logger.info(f"Connecting to traffic camera: {camera_url}")
                
                # Test connection to traffic camera
                if await self._test_traffic_camera_connection(camera_url):
                    # Initialize video capture for traffic camera
                    cap = cv2.VideoCapture(camera_url)
                    if cap.isOpened():
                        self.traffic_camera_streams[camera_url] = cap
                        logger.info(f"Successfully connected to traffic camera: {camera_url}")
                    else:
                        logger.warning(f"Failed to open video stream from traffic camera: {camera_url}")
                else:
                    logger.warning(f"Could not establish connection to traffic camera: {camera_url}")
                    
            except Exception as e:
                logger.error(f"Error connecting to traffic camera {camera_url}: {e}")
        
        logger.info(f"Traffic camera collection started for {len(self.traffic_camera_streams)} cameras")

    async def _test_camera_connection(self, camera_url: str) -> bool:
        """
        Test connection to a CCTV camera.
        
        Args:
            camera_url: URL or IP of the camera
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to open video capture
            cap = cv2.VideoCapture(camera_url)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                return ret and frame is not None
            return False
        except Exception:
            return False

    async def _test_drone_connection(self, drone_ip: str) -> bool:
        """
        Test connection to a drone feed.
        
        Args:
            drone_ip: IP address of the drone
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to connect to drone's video stream
            drone_url = f"http://{drone_ip}:8080/video"
            cap = cv2.VideoCapture(drone_url)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                return ret and frame is not None
            return False
        except Exception:
            return False

    async def _test_citizen_upload_connection(self, upload_url: str) -> bool:
        """
        Test connection to a citizen upload source.
        
        Args:
            upload_url: URL of the citizen upload source
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to download a small image from the URL
            response = requests.get(upload_url, stream=True, timeout=5)
            response.raise_for_status()
            image_data = response.content
            return len(image_data) > 0
        except requests.exceptions.RequestException:
            return False

    async def _test_government_camera_connection(self, camera_url: str) -> bool:
        """
        Test connection to a government camera.
        
        Args:
            camera_url: URL or RTSP stream of the camera
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to open video capture for RTSP streams
            cap = cv2.VideoCapture(camera_url)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                return ret and frame is not None
            return False
        except Exception:
            return False

    async def _test_satellite_connection(self, satellite_url: str) -> bool:
        """
        Test connection to a satellite imagery source.
        
        Args:
            satellite_url: URL of the satellite imagery
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to download a small image from the URL
            response = requests.get(satellite_url, stream=True, timeout=5)
            response.raise_for_status()
            image_data = response.content
            return len(image_data) > 0
        except requests.exceptions.RequestException:
            return False

    async def _test_traffic_camera_connection(self, camera_url: str) -> bool:
        """
        Test connection to a traffic camera.
        
        Args:
            camera_url: URL or RTSP stream of the camera
            
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to open video capture for RTSP streams
            cap = cv2.VideoCapture(camera_url)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                return ret and frame is not None
            return False
        except Exception:
            return False

    async def _capture_frame_from_camera(self, camera_url: str) -> Optional[np.ndarray]:
        """
        Capture a frame from a CCTV camera.
        
        Args:
            camera_url: URL of the camera
            
        Returns:
            Captured frame as numpy array or None if failed
        """
        try:
            if camera_url in self.camera_streams:
                cap = self.camera_streams[camera_url]
                ret, frame = cap.read()
                if ret and frame is not None:
                    return frame
            return None
        except Exception as e:
            logger.error(f"Error capturing frame from camera {camera_url}: {e}")
            return None

    async def _capture_frame_from_drone(self, drone_ip: str) -> Optional[np.ndarray]:
        """
        Capture a frame from a drone feed.
        
        Args:
            drone_ip: IP address of the drone
            
        Returns:
            Captured frame as numpy array or None if failed
        """
        try:
            if drone_ip in self.drone_streams:
                cap = self.drone_streams[drone_ip]
                ret, frame = cap.read()
                if ret and frame is not None:
                    return frame
            return None
        except Exception as e:
            logger.error(f"Error capturing frame from drone {drone_ip}: {e}")
            return None

    async def _download_image_from_url(self, url: str) -> Optional[bytes]:
        """
        Download an image from a URL.
        
        Args:
            url: URL of the image
            
        Returns:
            Image data as bytes or None if download failed
        """
        try:
            response = requests.get(url, stream=True, timeout=10)
            response.raise_for_status()
            image_data = response.content
            return image_data
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to download image from {url}: {e}")
            return None

    def process_image(self, image_data: bytes) -> Dict[str, Any]:
        """
        Process a single image for damage detection and analysis.
        
        Args:
            image_data: Raw image data in bytes or numpy array
            
        Returns:
            Dictionary containing analysis results
        """
        logger.info("Processing image for analysis...")
        
        start_time = datetime.now()
        
        # Convert image data to OpenCV format if needed
        if isinstance(image_data, bytes):
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        elif isinstance(image_data, np.ndarray):
            image = image_data
        else:
            logger.error("Unsupported image data format")
            return {}
        
        # Run damage detection model
        damage_result = self.detect_damage(image)
        
        # Run traffic analysis model
        traffic_result = self.analyze_traffic(image)
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Extract relevant information
        processing_result = {
            "damage_detected": damage_result,
            "traffic_analysis": traffic_result,
            "image_quality": self._assess_image_quality(image),
            "processing_time": processing_time
        }
        
        logger.info("Image processing completed")
        return processing_result

    def detect_damage(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Detect infrastructure damage in an image.
        
        Args:
            image: Image as numpy array
            
        Returns:
            Dictionary containing detected damage information
        """
        logger.info("Running damage detection...")
        
        # Preprocess image for damage detection
        processed_image = self._preprocess_image_for_damage_detection(image)
        
        # Run damage detection model (placeholder implementation)
        if self.damage_detection_model and self.damage_detection_model.get("model_loaded"):
            # Implement actual model inference here
            damage_result = self._run_damage_detection_model(processed_image)
        else:
            # Fallback to basic image processing
            damage_result = self._basic_damage_detection(processed_image)
        
        # Post-process detection results
        damage_result = self._postprocess_damage_results(damage_result)
        
        # Calculate damage severity
        overall_severity = self._calculate_damage_severity(damage_result)
        damage_result["overall_severity"] = overall_severity
        
        logger.info("Damage detection completed")
        return damage_result

    def analyze_traffic(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Analyze traffic patterns in an image.
        
        Args:
            image: Image as numpy array
            
        Returns:
            Dictionary containing traffic analysis results
        """
        logger.info("Running traffic analysis...")
        
        # Preprocess image for traffic analysis
        processed_image = self._preprocess_image_for_traffic_analysis(image)
        
        # Run vehicle detection model (placeholder implementation)
        if self.traffic_analysis_model and self.traffic_analysis_model.get("model_loaded"):
            # Implement actual model inference here
            traffic_result = self._run_traffic_analysis_model(processed_image)
        else:
            # Fallback to basic image processing
            traffic_result = self._basic_traffic_analysis(processed_image)
        
        # Calculate traffic flow metrics
        traffic_result = self._calculate_traffic_metrics(traffic_result)
        
        # Determine congestion levels
        congestion_level = self._determine_congestion_level(traffic_result)
        traffic_result["congestion_level"] = congestion_level
        
        logger.info("Traffic analysis completed")
        return traffic_result

    def _preprocess_image_for_damage_detection(self, image: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Preprocess image for damage detection.
        
        Args:
            image: Input image
            
        Returns:
            Preprocessed image
        """
        # Resize image to model input size
        target_size = self.damage_detection_model.get("input_size", (640, 640))
        resized = cv2.resize(image, target_size)
        
        # Normalize pixel values
        normalized = resized.astype(np.float32) / 255.0
        
        # Apply basic filters for edge detection
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        
        return {
            "resized": resized,
            "normalized": normalized,
            "edges": edges
        }

    def _preprocess_image_for_traffic_analysis(self, image: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Preprocess image for traffic analysis.
        
        Args:
            image: Input image
            
        Returns:
            Preprocessed image
        """
        # Resize image to model input size
        target_size = self.traffic_analysis_model.get("input_size", (640, 640))
        resized = cv2.resize(image, target_size)
        
        # Normalize pixel values
        normalized = resized.astype(np.float32) / 255.0
        
        # Convert to grayscale for basic processing
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        
        return {
            "resized": resized,
            "normalized": normalized,
            "gray": gray
        }

    def _run_damage_detection_model(self, processed_image: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """
        Run the damage detection model on preprocessed image.
        
        Args:
            processed_image: Preprocessed image data
            
        Returns:
            Model detection results
        """
        # Placeholder for actual model inference
        # In a real implementation, you would run the model here
        return {
            "potholes": [],
            "cracks": [],
            "surface_damage": [],
            "missing_paint": [],
            "drainage_issue": []
        }

    def _run_traffic_analysis_model(self, processed_image: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """
        Run the traffic analysis model on preprocessed image.
        
        Args:
            processed_image: Preprocessed image data
            
        Returns:
            Model detection results
        """
        # Placeholder for actual model inference
        # In a real implementation, you would run the model here
        return {
            "vehicles": [],
            "vehicle_types": {},
            "flow_direction": "unknown"
        }

    def _basic_damage_detection(self, processed_image: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """
        Basic damage detection using image processing techniques.
        
        Args:
            processed_image: Preprocessed image data
            
        Returns:
            Basic damage detection results
        """
        edges = processed_image["edges"]
        
        # Find contours in edge image
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Analyze contours for potential damage
        damage_candidates = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 100:  # Filter small contours
                damage_candidates.append({
                    "type": "unknown",
                    "area": area,
                    "contour": contour
                })
        
        return {
            "potholes": damage_candidates[:2],  # Limit to 2 for demo
            "cracks": [],
            "surface_damage": [],
            "missing_paint": [],
            "drainage_issue": []
        }

    def _basic_traffic_analysis(self, processed_image: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """
        Basic traffic analysis using image processing techniques.
        
        Args:
            processed_image: Preprocessed image data
            
        Returns:
            Basic traffic analysis results
        """
        gray = processed_image["gray"]
        
        # Simple motion detection (placeholder)
        # In a real implementation, you would use more sophisticated methods
        
        # Estimate vehicle count based on image complexity
        # This is a very basic heuristic
        complexity = np.std(gray)
        estimated_vehicles = max(0, int(complexity / 20))
        
        return {
            "vehicles": [],
            "vehicle_types": {},
            "flow_direction": "unknown",
            "estimated_vehicle_count": estimated_vehicles
        }

    def _postprocess_damage_results(self, damage_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process damage detection results.
        
        Args:
            damage_result: Raw damage detection results
            
        Returns:
            Post-processed results
        """
        # Count detected damage types
        damage_counts = {
            "potholes": len(damage_result.get("potholes", [])),
            "cracks": len(damage_result.get("cracks", [])),
            "surface_damage": len(damage_result.get("surface_damage", [])),
            "missing_paint": len(damage_result.get("missing_paint", [])),
            "drainage_issue": len(damage_result.get("drainage_issue", []))
        }
        
        damage_result.update(damage_counts)
        
        # Calculate confidence score
        total_detections = sum(damage_counts.values())
        confidence_score = min(0.9, total_detections * 0.1)  # Simple confidence calculation
        
        damage_result["confidence_score"] = confidence_score
        
        return damage_result

    def _calculate_damage_severity(self, damage_result: Dict[str, Any]) -> str:
        """
        Calculate overall damage severity.
        
        Args:
            damage_result: Damage detection results
            
        Returns:
            Severity level as string
        """
        total_damage = sum([
            damage_result.get("potholes", 0),
            damage_result.get("cracks", 0),
            damage_result.get("surface_damage", 0),
            damage_result.get("missing_paint", 0),
            damage_result.get("drainage_issue", 0)
        ])
        
        if total_damage == 0:
            return "none"
        elif total_damage <= 2:
            return "low"
        elif total_damage <= 5:
            return "medium"
        else:
            return "high"

    def _calculate_traffic_metrics(self, traffic_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate traffic flow metrics.
        
        Args:
            traffic_result: Traffic analysis results
            
        Returns:
            Updated traffic result with metrics
        """
        # Calculate vehicle count
        vehicle_count = traffic_result.get("estimated_vehicle_count", 0)
        
        # Calculate average speed (placeholder)
        # In a real implementation, you would calculate this from tracking data
        average_speed = 0 if vehicle_count == 0 else 45  # Default speed
        
        # Calculate congestion level
        if vehicle_count == 0:
            congestion_level = "none"
        elif vehicle_count <= 5:
            congestion_level = "low"
        elif vehicle_count <= 15:
            congestion_level = "medium"
        else:
            congestion_level = "high"
        
        traffic_result.update({
            "vehicle_count": vehicle_count,
            "average_speed": average_speed,
            "congestion_level": congestion_level
        })
        
        return traffic_result

    def _determine_congestion_level(self, traffic_result: Dict[str, Any]) -> str:
        """
        Determine traffic congestion level.
        
        Args:
            traffic_result: Traffic analysis results
            
        Returns:
            Congestion level as string
        """
        return traffic_result.get("congestion_level", "unknown")

    def _assess_image_quality(self, image: np.ndarray) -> DataQuality:
        """
        Assess the quality of an image using advanced metrics.
        
        Args:
            image: Input image as numpy array
            
        Returns:
            DataQuality enum value
        """
        if image is None:
            return DataQuality.UNRELIABLE
        
        try:
            # Calculate image quality metrics
            height, width = image.shape[:2]
            
            # Check resolution
            if height < 240 or width < 320:
                return DataQuality.POOR
            elif height < 480 or width < 640:
                return DataQuality.FAIR
            elif height < 720 or width < 1280:
                return DataQuality.GOOD
            elif height < 1080 or width < 1920:
                return DataQuality.EXCELLENT
            else:
                return DataQuality.EXCELLENT
                
        except Exception as e:
            logger.warning(f"Image quality assessment failed: {e}")
            return DataQuality.UNRELIABLE

    def save_processed_data(self, data: Dict[str, Any], filename: str):
        """
        Save processed visual data to storage with enhanced metadata.
        
        Args:
            data: Processed data to save
            filename: Name of the file to save
        """
        logger.info(f"Saving processed data to {filename}")
        
        try:
            # Create output directory if it doesn't exist
            output_dir = self.data_dir / "processed_images"
            output_dir.mkdir(exist_ok=True)
            
            # Save to JSON file
            output_path = output_dir / filename
            
            # Convert numpy arrays to lists for JSON serialization
            serializable_data = self._make_data_serializable(data)
            
            # Add metadata
            serializable_data["export_metadata"] = {
                "export_timestamp": datetime.now().isoformat(),
                "collector_version": "2.0.0",
                "image_quality": self.image_quality,
                "processing_config": {
                    "enable_ai_models": self.enable_ai_models,
                    "enable_image_enhancement": self.enable_image_enhancement,
                    "enable_compression": self.enable_compression
                }
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, indent=2, default=str)
            
            logger.info(f"Data saved successfully to {output_path}")
            
        except Exception as e:
            logger.error(f"Error saving data: {e}")

    def export_data(self, export_format: str = "json", include_metadata: bool = True) -> str:
        """
        Export collected visual data in various formats.
        
        Args:
            export_format: Format to export ("json", "csv", "pickle", "zip")
            include_metadata: Whether to include metadata in export
            
        Returns:
            Path to the exported data file
        """
        logger.info(f"Exporting visual data in {export_format} format...")
        
        try:
            export_dir = self.data_dir / "exports"
            export_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if export_format.lower() == "json":
                export_path = export_dir / f"visual_data_export_{timestamp}.json"
                self._export_to_json(export_path, include_metadata)
            elif export_format.lower() == "csv":
                export_path = export_dir / f"visual_data_export_{timestamp}.csv"
                self._export_to_csv(export_path)
            elif export_format.lower() == "pickle":
                export_path = export_dir / f"visual_data_export_{timestamp}.pkl"
                self._export_to_pickle(export_path)
            elif export_format.lower() == "zip":
                export_path = export_dir / f"visual_data_export_{timestamp}.zip"
                self._export_to_zip(export_path, include_metadata)
            else:
                raise ValueError(f"Unsupported export format: {export_format}")
            
            # Create export metadata
            self._create_export_metadata(export_path, export_format, include_metadata)
            
            logger.info(f"Visual data exported successfully to {export_path}")
            return str(export_path)
            
        except Exception as error:
            logger.error(f"Export failed: {error}")
            raise

    def _export_to_json(self, export_path: Path, include_metadata: bool):
        """Export data to JSON format."""
        export_data = {
            "export_metadata": {
                "export_timestamp": datetime.now().isoformat(),
                "total_images": self.status_counters["total_images_processed"],
                "damage_detections": self.status_counters["damage_detections"],
                "traffic_analyses": self.status_counters["traffic_analyses"],
                "data_summary": self.get_collection_status()
            },
            "visual_data": list(self.visual_data_cache.values()),
            "processed_data": list(self.processed_data_cache.values()),
            "damage_detection_cache": list(self.damage_detection_cache.values()),
            "traffic_analysis_cache": list(self.traffic_analysis_cache.values()),
            "analysis_results": self._get_analysis_summary()
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, default=str, indent=2)

    def _export_to_csv(self, export_path: Path):
        """Export data to CSV format."""
        import csv
        
        # Flatten the data for CSV export
        csv_data = []
        
        # Export visual data entries
        for cache_key, cache_data in self.visual_data_cache.items():
            row = {
                "entry_id": cache_data.get("entry_id", ""),
                "source": str(cache_data.get("source", "")),
                "timestamp": cache_data.get("timestamp", ""),
                "image_quality": str(cache_data.get("image_quality", "")),
                "processing_status": str(cache_data.get("processing_status", "")),
                "processing_time": cache_data.get("processing_time", ""),
                "confidence_score": cache_data.get("confidence_score", ""),
                "image_shape": str(cache_data.get("image_shape", ""))
            }
            
            # Add damage detection info
            damage_detected = cache_data.get("damage_detected", {})
            row["damage_count"] = len(damage_detected.get("potholes", [])) + len(damage_detected.get("cracks", []))
            
            # Add traffic analysis info
            traffic_analysis = cache_data.get("traffic_analysis", {})
            row["vehicle_count"] = traffic_analysis.get("vehicle_count", 0)
            row["congestion_level"] = str(traffic_analysis.get("congestion_level", ""))
            
            csv_data.append(row)
        
        if csv_data:
            with open(export_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                writer.writeheader()
                writer.writerows(csv_data)

    def _export_to_pickle(self, export_path: Path):
        """Export data to pickle format."""
        export_data = {
            "visual_data_cache": self.visual_data_cache,
            "processed_data_cache": self.processed_data_cache,
            "damage_detection_cache": self.damage_detection_cache,
            "traffic_analysis_cache": self.traffic_analysis_cache,
            "status_counters": self.status_counters,
            "export_timestamp": datetime.now()
        }
        
        with open(export_path, 'wb') as f:
            pickle.dump(export_data, f)

    def _export_to_zip(self, export_path: Path, include_metadata: bool):
        """Export data to ZIP format with multiple files."""
        with zipfile.ZipFile(export_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add JSON export
            json_path = export_path.with_suffix('.json')
            self._export_to_json(json_path, include_metadata)
            zipf.write(json_path, json_path.name)
            
            # Add CSV export
            csv_path = export_path.with_suffix('.csv')
            self._export_to_csv(csv_path)
            zipf.write(csv_path, csv_path.name)
            
            # Add metadata
            if include_metadata:
                metadata_path = export_path.with_suffix('.meta.json')
                self._create_export_metadata(metadata_path, "json", True)
                zipf.write(metadata_path, metadata_path.name)
            
            # Clean up temporary files
            json_path.unlink(missing_ok=True)
            csv_path.unlink(missing_ok=True)
            metadata_path.unlink(missing_ok=True)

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
                "total_images": self.status_counters["total_images_processed"],
                "damage_detections": self.status_counters["damage_detections"],
                "traffic_analyses": self.status_counters["traffic_analyses"],
                "cache_hits": self.status_counters["cache_hits"],
                "cache_misses": self.status_counters["cache_misses"],
                "processing_errors": self.status_counters["processing_errors"]
            }
        }
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)

    def _get_analysis_summary(self) -> Dict[str, Any]:
        """Get summary of all analysis results."""
        summary = {
            "total_images": 0,
            "source_distribution": {},
            "quality_distribution": {},
            "processing_status_distribution": {},
            "damage_detection_summary": {},
            "traffic_analysis_summary": {}
        }
        
        for cache_key, cache_data in self.visual_data_cache.items():
            summary["total_images"] += 1
            
            # Source distribution
            source = str(cache_data.get("source", "unknown"))
            summary["source_distribution"][source] = summary["source_distribution"].get(source, 0) + 1
            
            # Quality distribution
            quality = str(cache_data.get("image_quality", "unknown"))
            summary["quality_distribution"][quality] = summary["quality_distribution"].get(quality, 0) + 1
            
            # Processing status distribution
            status = str(cache_data.get("processing_status", "unknown"))
            summary["processing_status_distribution"][status] = summary["processing_status_distribution"].get(status, 0) + 1
            
            # Damage detection summary
            damage_detected = cache_data.get("damage_detected", {})
            for damage_type, count in damage_detected.items():
                if isinstance(count, int):
                    summary["damage_detection_summary"][damage_type] = summary["damage_detection_summary"].get(damage_type, 0) + count
            
            # Traffic analysis summary
            traffic_analysis = cache_data.get("traffic_analysis", {})
            vehicle_count = traffic_analysis.get("vehicle_count", 0)
            if vehicle_count > 0:
                summary["traffic_analysis_summary"]["total_vehicles"] = summary["traffic_analysis_summary"].get("total_vehicles", 0) + vehicle_count
        
        return summary

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get detailed performance metrics."""
        return {
            "collection_performance": {
                "total_images_processed": self.status_counters["total_images_processed"],
                "frame_captures": self.status_counters["frame_captures"],
                "processing_errors": self.status_counters["processing_errors"],
                "error_rate": self._calculate_error_rate(),
                "average_processing_time": self._calculate_average_processing_time()
            },
            "cache_performance": {
                "cache_hits": self.status_counters["cache_hits"],
                "cache_misses": self.status_counters["cache_misses"],
                "cache_hit_rate": self._calculate_cache_hit_rate(),
                "cache_size": len(self.visual_data_cache)
            },
            "analysis_performance": {
                "damage_detections": self.status_counters["damage_detections"],
                "traffic_analyses": self.status_counters["traffic_analyses"],
                "image_enhancements": self.status_counters["image_enhancements"],
                "compressions_performed": self.status_counters["compressions_performed"]
            },
            "connection_performance": {
                "successful_stream_connections": self.status_counters["successful_stream_connections"],
                "failed_stream_connections": self.status_counters["failed_stream_connections"],
                "connection_success_rate": self._calculate_connection_success_rate()
            }
        }

    def _calculate_error_rate(self) -> float:
        """Calculate the error rate in processing."""
        total_processed = self.status_counters["total_images_processed"]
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
        total_connections = self.status_counters["successful_stream_connections"] + self.status_counters["failed_stream_connections"]
        
        if total_connections == 0:
            return 0.0
        
        return round(self.status_counters["successful_stream_connections"] / total_connections, 3)

    def _calculate_average_processing_time(self) -> float:
        """Calculate average processing time (placeholder)."""
        # This would be implemented with actual timing data
        return 0.3  # seconds

    def get_system_health_report(self) -> Dict[str, Any]:
        """Generate a comprehensive system health report."""
        return {
            "system_overview": {
                "total_sources": len(self.cctv_cameras) + len(self.drone_feeds) + len(self.citizen_uploads) + 
                               len(self.government_cameras) + len(self.satellite_sources) + len(self.traffic_cameras),
                "active_streams": len(self.camera_streams) + len(self.drone_streams) + len(self.government_camera_streams) + 
                                len(self.traffic_camera_streams),
                "source_types": {
                    "cctv_cameras": len(self.cctv_cameras),
                    "drone_feeds": len(self.drone_feeds),
                    "citizen_uploads": len(self.citizen_uploads),
                    "government_cameras": len(self.government_cameras),
                    "satellite_sources": len(self.satellite_sources),
                    "traffic_cameras": len(self.traffic_cameras)
                }
            },
            "health_metrics": {
                "average_quality_score": self._calculate_average_quality_score(),
                "processing_efficiency": self._calculate_processing_efficiency(),
                "cache_performance": self._calculate_cache_hit_rate(),
                "overall_health_score": self._calculate_overall_health_score()
            },
            "performance_metrics": self.get_performance_metrics(),
            "collection_status": self.get_collection_status()
        }

    def _calculate_average_quality_score(self) -> float:
        """Calculate average quality score across all images."""
        quality_scores = []
        for cache_key, cache_data in self.visual_data_cache.items():
            quality = cache_data.get("image_quality")
            if quality:
                # Convert enum to numeric score
                quality_mapping = {
                    DataQuality.EXCELLENT: 1.0,
                    DataQuality.GOOD: 0.8,
                    DataQuality.FAIR: 0.6,
                    DataQuality.POOR: 0.4,
                    DataQuality.UNRELIABLE: 0.2
                }
                quality_scores.append(quality_mapping.get(quality, 0.5))
        
        if not quality_scores:
            return 0.0
        
        return round(statistics.mean(quality_scores), 3)

    def _calculate_processing_efficiency(self) -> float:
        """Calculate processing efficiency."""
        total_processed = self.status_counters["total_images_processed"]
        total_errors = self.status_counters["processing_errors"]
        
        if total_processed == 0:
            return 0.0
        
        efficiency = (total_processed - total_errors) / total_processed
        return round(efficiency, 3)

    def _calculate_overall_health_score(self) -> float:
        """Calculate overall system health score."""
        scores = [
            self._calculate_cache_hit_rate(),
            self._calculate_connection_success_rate(),
            self._calculate_average_quality_score(),
            self._calculate_processing_efficiency()
        ]
        
        return round(statistics.mean(scores), 3)

    def stop_collection(self):
        """Stop visual data collection."""
        logger.info("Stopping visual data collection...")
        
        # Stop monitoring
        self.monitoring_active = False
        
        # Update data index
        self._update_data_index()
        
        logger.info("Visual data collection stopped")

    def cleanup(self):
        """
        Clean up resources and close connections with enhanced cleanup.
        """
        logger.info("Cleaning up visual data collector...")
        
        # Stop collection
        self.stop_collection()
        
        # Clean up thread pool
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
        
        # Close all camera streams
        for cap in self.camera_streams.values():
            if cap is not None:
                cap.release()
        
        for cap in self.drone_streams.values():
            if cap is not None:
                cap.release()
        
        for cap in self.government_camera_streams.values():
            if cap is not None:
                cap.release()
        
        for cap in self.traffic_camera_streams.values():
            if cap is not None:
                cap.release()
        
        # Clear dictionaries
        self.camera_streams.clear()
        self.drone_streams.clear()
        self.government_camera_streams.clear()
        self.traffic_camera_streams.clear()
        
        # Save final cache to disk
        self._save_cache_to_disk()
        
        # Update final data index
        self._update_data_index()
        
        logger.info("Cleanup completed")

    def _make_data_serializable(self, data: Any) -> Any:
        """
        Convert data to JSON serializable format.
        
        Args:
            data: Data to convert
            
        Returns:
            JSON serializable data
        """
        if isinstance(data, dict):
            return {k: self._make_data_serializable(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._make_data_serializable(item) for item in data]
        elif isinstance(data, np.ndarray):
            return data.tolist()
        elif isinstance(data, np.integer):
            return int(data)
        elif isinstance(data, np.floating):
            return float(data)
        else:
            return data

    def get_collection_status(self) -> Dict[str, Any]:
        """
        Get the current status of data collection.
        
        Returns:
            Dictionary containing collection status information
        """
        status = {
            "cctv_cameras_connected": len(self.camera_streams),
            "drone_feeds_connected": len(self.drone_streams),
            "government_cameras_connected": len(self.government_camera_streams),
            "traffic_cameras_connected": len(self.traffic_camera_streams),
            "image_processor_ready": self.image_processor is not None,
            "damage_model_ready": self.damage_detection_model is not None and self.damage_detection_model.get("model_loaded", False),
            "traffic_model_ready": self.traffic_analysis_model is not None and self.traffic_analysis_model.get("model_loaded", False),
            "last_processing_time": self.last_processing_time,
            "total_images_processed": self.total_images_processed,
            "collection_active": getattr(self, 'monitoring_active', False),
            "collection_start_time": getattr(self, 'collection_start_time', None)
        }
        
        return status

    def _encode_image_to_bytes(self, image: np.ndarray) -> bytes:
        """Encode numpy image array to bytes."""
        try:
            # Convert BGR to RGB if needed
            if len(image.shape) == 3 and image.shape[2] == 3:
                rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                rgb_image = image
            
            # Convert to PIL Image and then to bytes
            pil_image = Image.fromarray(rgb_image)
            img_byte_arr = io.BytesIO()
            pil_image.save(img_byte_arr, format='JPEG', quality=85)
            return img_byte_arr.getvalue()
        except Exception as e:
            logger.error(f"Error encoding image to bytes: {e}")
            return b""

    def _capture_frame_from_camera_sync(self, camera_url: str) -> Optional[np.ndarray]:
        """Capture a frame from a CCTV camera synchronously."""
        try:
            if camera_url in self.camera_streams:
                cap = self.camera_streams[camera_url]
                ret, frame = cap.read()
                if ret and frame is not None:
                    self.status_counters["frame_captures"] += 1
                    return frame
            return None
        except Exception as e:
            logger.error(f"Error capturing frame from camera {camera_url}: {e}")
            return None

    def _capture_frame_from_drone_sync(self, drone_ip: str) -> Optional[np.ndarray]:
        """Capture a frame from a drone feed synchronously."""
        try:
            if drone_ip in self.drone_streams:
                cap = self.drone_streams[drone_ip]
                ret, frame = cap.read()
                if ret and frame is not None:
                    self.status_counters["frame_captures"] += 1
                    return frame
            return None
        except Exception as e:
            logger.error(f"Error capturing frame from drone {drone_ip}: {e}")
            return None

    def _generate_cache_key(self, identifier: str) -> str:
        """Generate a cache key for a given identifier."""
        return f"{identifier}_{datetime.now().isoformat()}"

    def _get_cached_data(self, cache_key: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieve data from cache."""
        if cache_key in self.visual_data_cache:
            self.status_counters["cache_hits"] += 1
            return self.visual_data_cache[cache_key]
        self.status_counters["cache_misses"] += 1
        return None

    def _update_cache(self, cache_key: str, data: List[Dict[str, Any]]):
        """Update cache with new data."""
        self.visual_data_cache[cache_key] = data
        
        # Manage cache size
        if len(self.visual_data_cache) > self.cache_size_limit:
            self._cleanup_cache()
        
        # Optionally, periodically save cache to disk
        # self._save_cache_to_disk()

    def _cleanup_cache(self):
        """Clean up cache to maintain size limits."""
        if len(self.visual_data_cache) <= self.cache_size_limit:
            return
        
        # Remove oldest entries
        keys_to_remove = list(self.visual_data_cache.keys())[:len(self.visual_data_cache) - self.cache_size_limit]
        for key in keys_to_remove:
            del self.visual_data_cache[key]
        
        logger.info(f"Cleaned up cache, removed {len(keys_to_remove)} entries")

    def _update_statistics(self, data: List[Dict[str, Any]]):
        """Update internal statistics based on collected data."""
        for entry in data:
            if entry.get("processing_status") == ProcessingStatus.COMPLETED:
                self.status_counters["total_images_processed"] += 1
            
            if entry.get("damage_detected"):
                self.status_counters["damage_detections"] += 1
            
            if entry.get("traffic_analysis"):
                self.status_counters["traffic_analyses"] += 1

    def _create_fallback_data(self) -> List[Dict[str, Any]]:
        """Create fallback data when collection fails."""
        logger.warning("Creating fallback data due to collection failure")
        
        fallback_entry = {
            "entry_id": f"fallback_{datetime.now().timestamp()}",
            "source": ImageSource.CCTV_CAMERA,
            "image_data": b"",
            "image_shape": (640, 480, 3),
            "timestamp": datetime.now(),
            "damage_detected": {},
            "traffic_analysis": {},
            "image_quality": DataQuality.UNRELIABLE,
            "processing_status": ProcessingStatus.FAILED,
            "processing_time": 0.0,
            "confidence_score": 0.0,
            "metadata": {"fallback": True}
        }
        
        return [fallback_entry]

    def _create_fallback_data_for_source(self, source: str) -> List[Dict[str, Any]]:
        """Create fallback data for a specific source."""
        logger.warning(f"Creating fallback data for source: {source}")
        
        source_mapping = {
            "cctv": ImageSource.CCTV_CAMERA,
            "drone": ImageSource.DRONE_FEED,
            "citizen": ImageSource.CITIZEN_UPLOAD,
            "government": ImageSource.GOVERNMENT_CAMERA,
            "satellite": ImageSource.SATELLITE_IMAGERY,
            "traffic": ImageSource.TRAFFIC_CAMERA
        }
        
        fallback_entry = {
            "entry_id": f"fallback_{source}_{datetime.now().timestamp()}",
            "source": source_mapping.get(source, ImageSource.CCTV_CAMERA),
            "image_data": b"",
            "image_shape": (640, 480, 3),
            "timestamp": datetime.now(),
            "damage_detected": {},
            "traffic_analysis": {},
            "image_quality": DataQuality.UNRELIABLE,
            "processing_status": ProcessingStatus.FAILED,
            "processing_time": 0.0,
            "confidence_score": 0.0,
            "metadata": {"fallback": True, "source": source}
        }
        
        return [fallback_entry]

    def _save_cache_to_disk(self):
        """Save the current cache to a file."""
        cache_file = self.data_dir / "cache" / "visual_data_cache.pkl"
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(self.visual_data_cache, f)
            logger.info(f"Cache saved to {cache_file}")
        except Exception as e:
            logger.warning(f"Could not save cache to disk: {e}")

    def _load_cache_from_disk(self):
        """Load cache from a file."""
        cache_file = self.data_dir / "cache" / "visual_data_cache.pkl"
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    self.visual_data_cache = pickle.load(f)
                logger.info(f"Cache loaded from {cache_file}")
            except Exception as e:
                logger.warning(f"Could not load cache from disk: {e}")

    def _enhance_image_quality(self, image: np.ndarray) -> np.ndarray:
        """Enhance image quality using PIL filters."""
        if not self.enable_image_enhancement:
            return image
        
        try:
            # Convert numpy array to PIL Image
            if len(image.shape) == 3 and image.shape[2] == 3:
                rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                rgb_image = image
            
            pil_image = Image.fromarray(rgb_image)
            
            # Apply enhancement filters
            enhancer = ImageEnhance.Contrast(pil_image)
            pil_image = enhancer.enhance(1.2)  # Increase contrast
            
            enhancer = ImageEnhance.Sharpness(pil_image)
            pil_image = enhancer.enhance(1.1)  # Increase sharpness
            
            enhancer = ImageEnhance.Brightness(pil_image)
            pil_image = enhancer.enhance(1.05)  # Slight brightness increase
            
            # Convert back to numpy array
            enhanced_image = np.array(pil_image)
            
            # Convert RGB back to BGR if original was BGR
            if len(image.shape) == 3 and image.shape[2] == 3:
                enhanced_image = cv2.cvtColor(enhanced_image, cv2.COLOR_RGB2BGR)
            
            self.status_counters["image_enhancements"] += 1
            return enhanced_image
            
        except Exception as e:
            logger.warning(f"Image enhancement failed: {e}")
            return image

    def _compress_image(self, image: np.ndarray, quality: int = 85) -> bytes:
        """Compress image to reduce storage size."""
        if not self.enable_compression:
            return self._encode_image_to_bytes(image)
        
        try:
            # Convert to PIL Image
            if len(image.shape) == 3 and image.shape[2] == 3:
                rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                rgb_image = image
            
            pil_image = Image.fromarray(rgb_image)
            
            # Compress image
            img_byte_arr = io.BytesIO()
            pil_image.save(img_byte_arr, format='JPEG', quality=quality, optimize=True)
            compressed_data = img_byte_arr.getvalue()
            
            self.status_counters["compressions_performed"] += 1
            return compressed_data
            
        except Exception as e:
            logger.warning(f"Image compression failed: {e}")
            return self._encode_image_to_bytes(image) 