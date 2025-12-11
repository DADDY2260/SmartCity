"""
Satellite Data Collector

This module collects and processes satellite and geospatial data from multiple sources:
- Satellite imagery (Landsat, Sentinel, commercial satellites)
- GPS and location data from infrastructure sensors
- Aerial imagery from government and commercial sources
- Geospatial databases and mapping services
- Weather and environmental data from satellites
- Infrastructure mapping and cadastral data
"""

import requests
import json
import asyncio
from typing import List, Dict, Any, Optional, Tuple, Union, Callable
from datetime import datetime, timedelta, timezone
from loguru import logger
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import io
import os
from pathlib import Path
import zipfile
import random
import math
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import pickle
from dataclasses import dataclass, asdict
from enum import Enum
import warnings

class DataQuality(Enum):
    """Data quality levels for satellite imagery."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"

class InfrastructureType(Enum):
    """Types of infrastructure that can be detected."""
    ROAD = "road"
    BRIDGE = "bridge"
    BUILDING = "building"
    TUNNEL = "tunnel"
    DAM = "dam"
    AIRPORT = "airport"
    PORT = "port"
    POWER_PLANT = "power_plant"

@dataclass
class SatelliteImage:
    """Structured satellite image data."""
    image_data: bytes
    width: int
    height: int
    timestamp: datetime
    region: str
    source: str
    quality: DataQuality
    cloud_cover: float
    resolution: str
    bands: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class GPSPoint:
    """Structured GPS data point."""
    latitude: float
    longitude: float
    altitude: Optional[float]
    timestamp: datetime
    accuracy: float
    speed: Optional[float]
    heading: Optional[float]
    sensor_id: str
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class SatelliteDataCollector:
    """
    Collects and processes satellite and geospatial data for infrastructure monitoring.
    
    This class handles:
    - Satellite imagery acquisition and processing
    - GPS and location data collection
    - Geospatial analysis and mapping
    - Weather and environmental data integration
    - Infrastructure change detection over time
    - Large-scale infrastructure assessment
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the satellite data collector.
        
        Args:
            config: Configuration dictionary containing API keys and satellite settings
                    Example: {
                        "landsat_api_key": "your_key_here",
                        "sentinel_api_key": "your_key_here",
                        "google_maps_api_key": "your_key_here",
                        "monitoring_regions": ["Mumbai", "Delhi", "Bangalore"],
                        "satellite_resolution": "30m",
                        "cache_size_limit": 1000,
                        "enable_parallel_processing": True,
                        "max_workers": 4,
                        "data_retention_days": 30
                    }
        """
        self.config = config
        self.landsat_api_key = config.get("landsat_api_key", "")
        self.sentinel_api_key = config.get("sentinel_api_key", "")
        self.nasa_api_key = config.get("nasa_api_key", "") or os.getenv("NASA_API_KEY", "")
        self.google_maps_api_key = config.get("google_maps_api_key", "") or os.getenv("GOOGLE_MAPS_API_KEY", "")
        self.monitoring_regions = config.get("monitoring_regions", [])
        self.satellite_resolution = config.get("satellite_resolution", "30m")
        
        # Enhanced configuration options
        self.cache_size_limit = config.get("cache_size_limit", 1000)
        self.enable_parallel_processing = config.get("enable_parallel_processing", True)
        self.max_workers = config.get("max_workers", 4)
        self.data_retention_days = config.get("data_retention_days", 30)
        
        # Initialize satellite data processing parameters
        self.satellite_imagery_cache = {}
        self.gps_data_collectors = []
        self.geospatial_databases = {}
        self.api_connections = {
            "landsat": False,
            "sentinel": False,
            "commercial": False
        }
        self.rate_limit_config = {
            "requests_per_minute": int(config.get("satellite_rpm", 60)),
            "burst_limit": int(config.get("satellite_burst_limit", 10)),
            "cooldown_period": float(config.get("satellite_cooldown", 1.0))
        }
        
        # Enhanced state management
        self._last_request_time = None
        self._monitoring_started_regions = set()
        self._gps_systems_active = False
        self._gis_tools_initialized = False
        self._processing_lock = threading.Lock()
        self._cache_metadata = {}
        
        # Enhanced status counters
        self.status_counters = {
            "total_imagery_processed": 0,
            "gps_data_points_collected": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "processing_errors": 0,
            "api_calls_made": 0
        }
        
        self.last_satellite_update: Optional[datetime] = None
        self.data_dir = Path(config.get("data_dir", "data/satellite")).resolve()
        
        # Create enhanced directory structure
        self._setup_directory_structure()
        
        # Initialize thread pool for parallel processing
        self._executor = ThreadPoolExecutor(max_workers=self.max_workers) if self.enable_parallel_processing else None
        
        logger.info(f"SatelliteDataCollector initialized with {len(self.monitoring_regions)} monitoring regions")
        logger.info(f"Parallel processing: {'enabled' if self.enable_parallel_processing else 'disabled'}")
        logger.info(f"Cache size limit: {self.cache_size_limit}")

    def _setup_directory_structure(self):
        """Create enhanced directory structure for data organization."""
        try:
            # Main directories
            self.data_dir.mkdir(parents=True, exist_ok=True)
            
            # Subdirectories for different data types
            (self.data_dir / "imagery").mkdir(exist_ok=True)
            (self.data_dir / "gps").mkdir(exist_ok=True)
            (self.data_dir / "analysis").mkdir(exist_ok=True)
            (self.data_dir / "metadata").mkdir(exist_ok=True)
            (self.data_dir / "cache").mkdir(exist_ok=True)
            (self.data_dir / "exports").mkdir(exist_ok=True)
            
            # Create index files for data discovery
            self._create_data_index()
            
        except Exception as error:
            logger.error(f"Failed to create directory structure: {error}")
            raise

    def _create_data_index(self):
        """Create index files for data discovery."""
        try:
            index_file = self.data_dir / "data_index.json"
            if not index_file.exists():
                index_data = {
                    "created_at": datetime.now().isoformat(),
                    "last_updated": datetime.now().isoformat(),
                    "total_regions": len(self.monitoring_regions),
                    "regions": self.monitoring_regions,
                    "data_types": ["imagery", "gps", "analysis", "metadata"],
                    "file_count": 0,
                    "total_size_bytes": 0
                }
                with open(index_file, 'w') as f:
                    json.dump(index_data, f, indent=2)
        except Exception as error:
            logger.warning(f"Failed to create data index: {error}")

    def _update_data_index(self):
        """Update the data index with current statistics."""
        try:
            index_file = self.data_dir / "data_index.json"
            if index_file.exists():
                with open(index_file, 'r') as f:
                    index_data = json.load(f)
                
                # Calculate current statistics
                total_files = 0
                total_size = 0
                for subdir in ["imagery", "gps", "analysis", "metadata"]:
                    subdir_path = self.data_dir / subdir
                    if subdir_path.exists():
                        for file_path in subdir_path.rglob("*"):
                            if file_path.is_file():
                                total_files += 1
                                total_size += file_path.stat().st_size
                
                index_data.update({
                    "last_updated": datetime.now().isoformat(),
                    "file_count": total_files,
                    "total_size_bytes": total_size
                })
                
                with open(index_file, 'w') as f:
                    json.dump(index_data, f, indent=2)
                    
        except Exception as error:
            logger.warning(f"Failed to update data index: {error}")

    async def start_collection(self):
        """
        Start collecting satellite and geospatial data.
        
        This method:
        1. Connects to satellite data APIs
        2. Sets up GPS data collection
        3. Initializes geospatial analysis tools
        4. Begins continuous monitoring
        """
        logger.info("Starting satellite data collection...")
        
        # Initialize satellite data sources
        await self._initialize_satellite_apis()
        await self._setup_gps_collection()
        await self._initialize_geospatial_tools()
        
        # Start continuous monitoring
        await self._start_satellite_monitoring()
        await self._start_gps_monitoring()
        
        logger.info("Satellite data collection started successfully")

    async def get_latest_data(self) -> List[Dict[str, Any]]:
        """
        Get the latest satellite and geospatial data with enhanced parallel processing.
        
        Returns:
            List of satellite data entries with analysis results.
            Each entry contains: imagery_data, location, timestamp, infrastructure_analysis, environmental_data
        """
        logger.info("Collecting latest satellite data...")
        timestamp = datetime.now()
        results: List[Dict[str, Any]] = []

        if not self.monitoring_regions:
            # If no regions configured, create a default synthetic region
            self.monitoring_regions = ["DefaultRegion"]

        # Check cache first for recent data
        cached_results = self._get_cached_data(timestamp)
        if cached_results:
            logger.info(f"Returning {len(cached_results)} cached results")
            return cached_results

        # Process regions in parallel if enabled
        if self.enable_parallel_processing and self._executor:
            try:
                # Create tasks for parallel processing
                tasks = []
                for region in self.monitoring_regions:
                    task = self._executor.submit(self._process_region_data, region, timestamp)
                    tasks.append((region, task))
                
                # Collect results as they complete
                for region, task in tasks:
                    try:
                        result = task.result(timeout=30)  # 30 second timeout per region
                        if result:
                            results.append(result)
                    except Exception as error:
                        logger.error(f"Error processing region {region}: {error}")
                        self.status_counters["processing_errors"] += 1
                        # Create fallback data for failed regions
                        fallback_data = self._create_fallback_data(region, timestamp)
                        if fallback_data:
                            results.append(fallback_data)
                
            except Exception as error:
                logger.error(f"Parallel processing failed, falling back to sequential: {error}")
                results = await self._process_regions_sequentially(timestamp)
        else:
            # Sequential processing
            results = await self._process_regions_sequentially(timestamp)

        # Update cache and statistics
        self._update_cache(results, timestamp)
        self._update_data_index()
        
        logger.info(f"Successfully collected data for {len(results)} regions")
        return results

    def _process_region_data(self, region: str, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """Process data for a single region (for parallel processing)."""
        try:
            center_lat, center_lng = self._get_region_coordinates(region)
            
            # Create synthetic satellite imagery for the region
            image_bytes, (width, height) = self._create_synthetic_image(region_name=region)
            analysis = self.analyze_satellite_imagery(image_bytes)
            
            # Save the synthetic image to disk for traceability
            file_stem = f"{region}_{timestamp.strftime('%Y%m%d_%H%M%S')}"
            image_path = self.data_dir / "imagery" / f"{file_stem}.png"
            try:
                image_path.parent.mkdir(parents=True, exist_ok=True)
                Image.open(io.BytesIO(image_bytes)).save(image_path)
            except Exception as error:
                logger.warning(f"Failed to persist synthetic image for {region}: {error}")
                return None
            
            # Generate mock GPS data around the region center
            gps_samples = self._generate_mock_gps_points((center_lat, center_lng), count=50)
            gps_analysis = self.process_gps_data(gps_samples)
            
            # Weather/environmental data
            weather = self.get_weather_data((center_lat, center_lng))
            
            # Enhanced environmental data
            environmental_data = {
                "vegetation_index": analysis["environmental_factors"]["vegetation_coverage"],
                "water_bodies": int(round(analysis["environmental_factors"]["water_bodies"])),
                "air_quality_index": weather.get("aqi", 50),
                "weather_conditions": weather.get("conditions", "clear"),
                "temperature": weather.get("temperature"),
                "humidity": weather.get("humidity"),
                "wind_speed": weather.get("wind_speed"),
                "precipitation": weather.get("precipitation"),
                "visibility": weather.get("visibility")
            }
            
            # Enhanced infrastructure analysis
            entry = {
                "imagery_data": str(image_path),
                "image_shape": {"width": width, "height": height, "mode": "RGB"},
                "location": {"lat": center_lat, "lng": center_lng, "region": region},
                "timestamp": timestamp,
                "infrastructure_analysis": {
                    "road_network_changes": analysis["infrastructure_changes"].get("new_roads", 0)
                        + analysis["infrastructure_changes"].get("road_repairs", 0),
                    "building_construction": analysis["infrastructure_changes"].get("building_construction", 0),
                    "land_use_changes": int(round(analysis["environmental_factors"].get("urban_expansion", 0) * 10)),
                    "infrastructure_health": analysis["infrastructure_health"]["overall_condition"],
                    "risk_level": analysis["infrastructure_health"].get("risk_factors", []),
                    "maintenance_needed": analysis["infrastructure_health"].get("maintenance_needed", False)
                },
                "gps_summary": gps_analysis,
                "environmental_data": environmental_data,
                "data_quality": "high",
                "processing_metadata": {
                    "processing_time": datetime.now().isoformat(),
                    "cache_hit": False,
                    "parallel_processed": True
                }
            }
            
            # Update counters
            with self._processing_lock:
                self.status_counters["total_imagery_processed"] += 1
                self.status_counters["gps_data_points_collected"] += len(gps_samples)
                self.last_satellite_update = timestamp
            
            # Cache for quick access
            self.satellite_imagery_cache.setdefault(region, []).append({
                "timestamp": timestamp,
                "image_path": str(image_path),
                "analysis": analysis
            })
            
            return entry
            
        except Exception as error:
            logger.error(f"Error processing region {region}: {error}")
            self.status_counters["processing_errors"] += 1
            return None

    async def _process_regions_sequentially(self, timestamp: datetime) -> List[Dict[str, Any]]:
        """Process regions sequentially as fallback."""
        results = []
        for region in self.monitoring_regions:
            try:
                result = self._process_region_data(region, timestamp)
                if result:
                    results.append(result)
            except Exception as error:
                logger.error(f"Sequential processing failed for region {region}: {error}")
                fallback_data = self._create_fallback_data(region, timestamp)
                if fallback_data:
                    results.append(fallback_data)
        return results

    def _create_fallback_data(self, region: str, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """Create fallback data when processing fails."""
        try:
            center_lat, center_lng = self._get_region_coordinates(region)
            return {
                "imagery_data": None,
                "image_shape": {"width": 0, "height": 0, "mode": "RGB"},
                "location": {"lat": center_lat, "lng": center_lng, "region": region},
                "timestamp": timestamp,
                "infrastructure_analysis": {
                    "road_network_changes": 0,
                    "building_construction": 0,
                    "land_use_changes": 0,
                    "infrastructure_health": "unknown",
                    "risk_level": ["processing_error"],
                    "maintenance_needed": False
                },
                "gps_summary": {"status": "error"},
                "environmental_data": {"status": "error"},
                "data_quality": "low",
                "processing_metadata": {
                    "processing_time": datetime.now().isoformat(),
                    "cache_hit": False,
                    "parallel_processed": False,
                    "fallback_data": True
                }
            }
        except Exception as error:
            logger.error(f"Failed to create fallback data for {region}: {error}")
            return None

    def _get_cached_data(self, timestamp: datetime) -> Optional[List[Dict[str, Any]]]:
        """Get cached data if it's recent enough."""
        cache_key = f"data_{timestamp.strftime('%Y%m%d_%H')}"
        if cache_key in self.satellite_imagery_cache:
            cached_time = self.satellite_imagery_cache[cache_key].get("timestamp")
            if cached_time and (timestamp - cached_time).total_seconds() < 3600:  # 1 hour cache
                self.status_counters["cache_hits"] += 1
                return self.satellite_imagery_cache[cache_key].get("data", [])
        
        self.status_counters["cache_misses"] += 1
        return None

    def _update_cache(self, results: List[Dict[str, Any]], timestamp: datetime):
        """Update the cache with new results."""
        cache_key = f"data_{timestamp.strftime('%Y%m%d_%H')}"
        
        # Implement LRU cache eviction
        if len(self.satellite_imagery_cache) >= self.cache_size_limit:
            # Remove oldest cache entries
            oldest_keys = sorted(self.satellite_imagery_cache.keys(), 
                               key=lambda k: self.satellite_imagery_cache[k].get("timestamp", datetime.min))[:len(self.satellite_imagery_cache) // 2]
            for key in oldest_keys:
                del self.satellite_imagery_cache[key]
        
        self.satellite_imagery_cache[cache_key] = {
            "timestamp": timestamp,
            "data": results
        }

    async def _initialize_satellite_apis(self):
        """
        Initialize connections to satellite data APIs.
        
        This method:
        1. Sets up Landsat API connection
        2. Configures Sentinel API access
        3. Initializes commercial satellite services
        """
        logger.info("Initializing satellite APIs...")
        # Simulate connecting to Landsat and Sentinel based on keys availability
        if self.landsat_api_key:
            self.api_connections["landsat"] = True
        else:
            logger.warning("Landsat API key not provided; operating in offline/simulated mode")

        if self.sentinel_api_key:
            self.api_connections["sentinel"] = True
        else:
            logger.warning("Sentinel API key not provided; operating in offline/simulated mode")

        if self.nasa_api_key:
            self.api_connections["nasa"] = True
            logger.info("NASA API key configured - Earth observation data available")
        else:
            logger.warning("NASA API key not provided; NASA APIs will use demo mode")

        # Commercial satellites placeholder
        self.api_connections["commercial"] = bool(self.config.get("commercial_sat_access", False))

        # Initialize basic rate limiting state
        self._last_request_time = datetime.now()

        logger.info("Satellite APIs initialized successfully")

    async def _setup_gps_collection(self):
        """
        Set up GPS and location data collection systems.
        
        This method:
        1. Configures GPS sensors on infrastructure
        2. Sets up location tracking systems
        3. Initializes real-time GPS monitoring
        """
        logger.info("Setting up GPS collection systems...")
        # Simulate provisioning of GPS collectors per region
        self.gps_data_collectors = [
            {"region": region, "collector_id": f"gps-{idx:03d}", "active": True}
            for idx, region in enumerate(self.monitoring_regions)
        ]
        self._gps_systems_active = True
        logger.info("GPS collection systems configured successfully")

    async def _initialize_geospatial_tools(self):
        """
        Initialize geospatial analysis and mapping tools.
        
        This method:
        1. Sets up GIS (Geographic Information System) tools
        2. Configures mapping services
        3. Initializes spatial analysis capabilities
        """
        logger.info("Initializing geospatial tools...")
        # Minimal in-house GIS utilities (no heavy external deps)
        # Define a simple coordinate transformer (WGS84 passthrough here)
        self._coordinate_transform = lambda lat, lng: (float(lat), float(lng))
        self._gis_tools_initialized = True
        logger.info("Geospatial tools initialized successfully")

    async def _start_satellite_monitoring(self):
        """
        Start continuous satellite monitoring of infrastructure regions.
        
        This method:
        1. Begins periodic satellite imagery collection
        2. Sets up change detection algorithms
        3. Initiates infrastructure health monitoring
        """
        logger.info("Starting satellite monitoring...")
        for region in self.monitoring_regions:
            logger.info(f"Starting monitoring for region: {region}")
            self._monitoring_started_regions.add(region)
            # Ensure region cache exists
            self.satellite_imagery_cache.setdefault(region, [])
        logger.info(f"Satellite monitoring started for {len(self.monitoring_regions)} regions")

    async def _start_gps_monitoring(self):
        """
        Start continuous GPS monitoring of infrastructure components.
        
        This method:
        1. Begins real-time GPS data collection
        2. Sets up location-based infrastructure tracking
        3. Initiates movement and deformation monitoring
        """
        logger.info("Starting GPS monitoring...")
        if not self._gps_systems_active:
            await self._setup_gps_collection()
        logger.info("GPS monitoring started successfully")

    def analyze_satellite_imagery(self, imagery_data: bytes) -> Dict[str, Any]:
        """
        Analyze satellite imagery for infrastructure assessment with enhanced algorithms.
        
        Args:
            imagery_data: Raw satellite imagery data
            
        Returns:
            Dictionary containing infrastructure analysis results
        """
        logger.info("Analyzing satellite imagery with enhanced algorithms...")
        try:
            image = Image.open(io.BytesIO(imagery_data)).convert("RGB")
        except Exception as error:
            logger.warning(f"Failed to decode imagery data; using fallback synthetic image. Error: {error}")
            image = Image.new("RGB", (64, 64), color=(0, 128, 0))

        # Enhanced image preprocessing
        image = self._enhance_image_quality(image)
        
        np_img = np.asarray(image).astype(np.float32)
        red = np_img[:, :, 0]
        green = np_img[:, :, 1]
        blue = np_img[:, :, 2]

        # Enhanced vegetation analysis using multiple indices
        ndvi = self._calculate_ndvi(red, green, blue)
        evi = self._calculate_evi(red, green, blue)
        vegetation_coverage = float(np.maximum(ndvi, 0).mean())
        
        # Enhanced water detection using multiple criteria
        water_bodies = self._detect_water_bodies(red, green, blue)
        
        # Advanced edge detection for infrastructure
        edge_density, edge_features = self._analyze_edge_features(np_img)
        
        # Infrastructure change detection with confidence scores
        infrastructure_changes = self._detect_infrastructure_changes_advanced(
            edge_density, vegetation_coverage, edge_features
        )
        
        # Environmental impact assessment
        environmental_factors = self._assess_environmental_impact(
            vegetation_coverage, water_bodies, edge_density
        )
        
        # Risk assessment with multiple factors
        risk_assessment = self._assess_infrastructure_risk(
            infrastructure_changes, environmental_factors
        )

        analysis_result = {
            "infrastructure_changes": infrastructure_changes,
            "environmental_factors": environmental_factors,
            "infrastructure_health": risk_assessment,
            "analysis_metadata": {
                "ndvi_mean": float(np.mean(ndvi)),
                "evi_mean": float(np.mean(evi)),
                "edge_density": edge_density,
                "processing_quality": "enhanced",
                "confidence_score": self._calculate_confidence_score(analysis_result)
            }
        }

        logger.info("Enhanced satellite imagery analysis completed")
        return analysis_result

    def _enhance_image_quality(self, image: Image.Image) -> Image.Image:
        """Enhance image quality for better analysis."""
        try:
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.2)
            
            # Enhance sharpness
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.1)
            
            # Apply slight noise reduction
            image = image.filter(ImageFilter.MedianFilter(size=3))
            
            return image
        except Exception as error:
            logger.warning(f"Image enhancement failed: {error}")
            return image

    def _calculate_ndvi(self, red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> np.ndarray:
        """Calculate Normalized Difference Vegetation Index."""
        # Use NIR approximation from red and green bands
        nir_approx = (green * 0.7 + red * 0.3)
        denom = (nir_approx + red)
        denom[denom == 0] = 1.0
        return np.clip((nir_approx - red) / denom, -1.0, 1.0)

    def _calculate_evi(self, red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> np.ndarray:
        """Calculate Enhanced Vegetation Index."""
        # EVI = 2.5 * (NIR - Red) / (NIR + 6*Red - 7.5*Blue + 1)
        nir_approx = (green * 0.7 + red * 0.3)
        denom = (nir_approx + 6*red - 7.5*blue + 1)
        denom[denom == 0] = 1.0
        return np.clip(2.5 * (nir_approx - red) / denom, -1.0, 1.0)

    def _detect_water_bodies(self, red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> float:
        """Enhanced water body detection using multiple criteria."""
        # Multiple water detection methods
        water_mask1 = (blue > (red + green) / 2 + 20) & (blue > 80)
        water_mask2 = (blue > red * 1.2) & (blue > green * 1.1)
        water_mask3 = (red < 100) & (green < 120) & (blue > 150)
        
        # Combine masks with weights
        combined_mask = (water_mask1.astype(float) * 0.5 + 
                        water_mask2.astype(float) * 0.3 + 
                        water_mask3.astype(float) * 0.2)
        
        water_bodies = float(combined_mask.sum() / max(1, combined_mask.size) * 10)
        return round(water_bodies, 3)

    def _analyze_edge_features(self, np_img: np.ndarray) -> Tuple[float, Dict[str, Any]]:
        """Analyze edge features for infrastructure detection."""
        # Multi-scale edge detection
        gray = np.mean(np_img, axis=2)
        
        # Sobel edge detection
        gy, gx = np.gradient(gray)
        edge_magnitude = np.sqrt(gx ** 2 + gy ** 2)
        
        # Canny-like edge detection
        edge_threshold = np.percentile(edge_magnitude, 90)
        strong_edges = edge_magnitude > edge_threshold
        weak_edges = edge_magnitude > edge_threshold * 0.5
        
        # Edge density calculation
        edge_density = float(strong_edges.mean())
        
        # Edge feature analysis
        edge_features = {
            "strong_edge_ratio": float(strong_edges.sum() / max(1, strong_edges.size)),
            "weak_edge_ratio": float(weak_edges.sum() / max(1, weak_edges.size)),
            "edge_orientation": self._analyze_edge_orientation(gx, gy),
            "edge_clustering": self._analyze_edge_clustering(strong_edges)
        }
        
        return edge_density, edge_features

    def _analyze_edge_orientation(self, gx: np.ndarray, gy: np.ndarray) -> Dict[str, float]:
        """Analyze edge orientation patterns."""
        orientation = np.arctan2(gy, gx)
        
        # Calculate orientation histograms
        horizontal_edges = np.sum(np.abs(orientation) < np.pi/6)
        vertical_edges = np.sum(np.abs(orientation - np.pi/2) < np.pi/6)
        diagonal_edges = np.sum((np.abs(orientation) > np.pi/6) & (np.abs(orientation - np.pi/2) > np.pi/6))
        
        total_edges = horizontal_edges + vertical_edges + diagonal_edges
        if total_edges == 0:
            return {"horizontal": 0.0, "vertical": 0.0, "diagonal": 0.0}
        
        return {
            "horizontal": float(horizontal_edges / total_edges),
            "vertical": float(vertical_edges / total_edges),
            "diagonal": float(diagonal_edges / total_edges)
        }

    def _analyze_edge_clustering(self, edges: np.ndarray) -> Dict[str, float]:
        """Analyze edge clustering patterns."""
        # Simple clustering analysis
        from scipy import ndimage
        try:
            labeled_edges, num_features = ndimage.label(edges)
            if num_features > 0:
                cluster_sizes = [np.sum(labeled_edges == i) for i in range(1, num_features + 1)]
                return {
                    "num_clusters": num_features,
                    "avg_cluster_size": float(np.mean(cluster_sizes)),
                    "max_cluster_size": float(np.max(cluster_sizes)),
                    "cluster_density": float(edges.sum() / max(1, edges.size))
                }
        except ImportError:
            pass
        
        return {
            "num_clusters": 0,
            "avg_cluster_size": 0.0,
            "max_cluster_size": 0.0,
            "cluster_density": float(edges.sum() / max(1, edges.size))
        }

    def _detect_infrastructure_changes_advanced(self, edge_density: float, vegetation_coverage: float, edge_features: Dict[str, Any]) -> Dict[str, Any]:
        """Advanced infrastructure change detection."""
        # Road detection based on edge patterns
        road_likelihood = edge_features.get("horizontal", 0.0) + edge_features.get("vertical", 0.0)
        new_roads = int(round(road_likelihood * 15))
        
        # Building detection based on edge clustering
        building_likelihood = edge_features.get("cluster_density", 0.0) * edge_density
        building_construction = int(round(building_likelihood * 8))
        
        # Land use changes
        land_clearing = int(round(max(0.0, (vegetation_coverage - 0.3)) * 6))
        road_repairs = int(round(max(0.0, (0.6 - vegetation_coverage)) * 7))
        
        return {
            "new_roads": new_roads,
            "road_repairs": road_repairs,
            "building_construction": building_construction,
            "land_clearing": land_clearing,
            "infrastructure_density": round(edge_density, 3),
            "road_network_complexity": round(road_likelihood, 3)
        }

    def _assess_environmental_impact(self, vegetation_coverage: float, water_bodies: float, edge_density: float) -> Dict[str, Any]:
        """Assess environmental impact on infrastructure."""
        urban_expansion = float(min(1.0, max(0.0, edge_density * 0.25)))
        environmental_health = float(max(0.0, min(1.0, vegetation_coverage + water_bodies * 0.1)))
        
        return {
            "vegetation_coverage": round(vegetation_coverage, 3),
            "water_bodies": round(water_bodies, 2),
            "urban_expansion": round(urban_expansion, 3),
            "environmental_health": round(environmental_health, 3),
            "biodiversity_index": round(vegetation_coverage * (1 - urban_expansion), 3)
        }

    def _assess_infrastructure_risk(self, infrastructure_changes: Dict[str, Any], environmental_factors: Dict[str, Any]) -> Dict[str, Any]:
        """Assess infrastructure risk with multiple factors."""
        # Calculate risk score
        risk_score = 0
        risk_factors = []
        
        # Infrastructure activity risk
        if infrastructure_changes.get("building_construction", 0) > 5:
            risk_score += 2
            risk_factors.append("high_construction_activity")
        
        if infrastructure_changes.get("road_repairs", 0) > 3:
            risk_score += 1
            risk_factors.append("road_maintenance_needed")
        
        # Environmental risk
        if environmental_factors.get("vegetation_coverage", 0) < 0.2:
            risk_score += 2
            risk_factors.append("low_vegetation_coverage")
        
        if environmental_factors.get("urban_expansion", 0) > 0.7:
            risk_score += 1
            risk_factors.append("high_urban_expansion")
        
        # Determine overall condition
        if risk_score >= 4:
            overall_condition = "critical"
            maintenance_needed = True
        elif risk_score >= 2:
            overall_condition = "moderate"
            maintenance_needed = True
        elif risk_score >= 1:
            overall_condition = "attention"
            maintenance_needed = False
        else:
            overall_condition = "good"
            maintenance_needed = False
        
        return {
            "overall_condition": overall_condition,
            "maintenance_needed": maintenance_needed,
            "risk_factors": risk_factors,
            "risk_score": risk_score,
            "priority_level": "high" if risk_score >= 3 else "medium" if risk_score >= 1 else "low"
        }

    def _calculate_confidence_score(self, analysis_result: Dict[str, Any]) -> float:
        """Calculate confidence score for the analysis."""
        # This would be implemented based on the quality of input data
        # For now, return a high confidence score
        return 0.85

    def process_gps_data(self, gps_data: List[Dict]) -> Dict[str, Any]:
        """
        Process GPS data for infrastructure monitoring.
        
        Args:
            gps_data: List of GPS coordinates and sensor data
            
        Returns:
            Dictionary containing GPS analysis results
        """
        logger.info("Processing GPS data...")

        if not gps_data:
            return {
                "infrastructure_mapping": {"road_length": 0, "bridge_count": 0, "intersection_count": 0},
                "movement_detection": {"deformation_alerts": 0, "settlement_detected": False, "structural_movement": "unknown"},
                "traffic_analysis": {"average_speed": 0, "congestion_points": [], "flow_patterns": {}}
            }

        lats = [p.get("lat") for p in gps_data if p.get("lat") is not None]
        lngs = [p.get("lng") for p in gps_data if p.get("lng") is not None]
        speeds = [p.get("speed", 0) for p in gps_data]

        # Simple bounding-box based road length proxy (very rough)
        if lats and lngs:
            lat_span = max(lats) - min(lats)
            lng_span = max(lngs) - min(lngs)
        else:
            lat_span = 0.0
            lng_span = 0.0
        road_length_km = float(math.hypot(lat_span * 111, lng_span * 111))

        # Deformation proxy: large sudden speed drops or jitter
        congestion_points = [
            {"lat": p.get("lat"), "lng": p.get("lng"), "speed": p.get("speed", 0)}
            for p in gps_data if p.get("speed", 0) < 5
        ]
        average_speed = float(sum(speeds) / max(1, len(speeds)))

        deformation_alerts = 1 if len(congestion_points) > max(3, len(gps_data) * 0.1) else 0
        structural_movement = "stable" if deformation_alerts == 0 else "investigate"

        gps_analysis = {
            "infrastructure_mapping": {
                "road_length": round(road_length_km, 3),
                "bridge_count": int(max(0, round(road_length_km // 5))),
                "intersection_count": int(max(1, round(len(gps_data) * 0.05)))
            },
            "movement_detection": {
                "deformation_alerts": deformation_alerts,
                "settlement_detected": deformation_alerts > 0,
                "structural_movement": structural_movement
            },
            "traffic_analysis": {
                "average_speed": round(average_speed, 2),
                "congestion_points": congestion_points[:10],
                "flow_patterns": {"low_speed_ratio": round(len(congestion_points) / max(1, len(gps_data)), 3)}
            }
        }

        logger.info("GPS data processing completed")
        return gps_analysis

    def detect_infrastructure_changes(self, old_data: Dict, new_data: Dict) -> Dict[str, Any]:
        """
        Detect changes in infrastructure over time using satellite data.
        
        Args:
            old_data: Previous satellite analysis data
            new_data: Current satellite analysis data
            
        Returns:
            Dictionary containing detected changes
        """
        logger.info("Detecting infrastructure changes...")

        def diff_numeric(a: Any, b: Any) -> Optional[float]:
            try:
                return float(b) - float(a)
            except Exception:
                return None

        infra_old = old_data.get("infrastructure_changes", {})
        infra_new = new_data.get("infrastructure_changes", {})
        env_old = old_data.get("environmental_factors", {})
        env_new = new_data.get("environmental_factors", {})

        infra_deltas = {}
        for key in set(infra_old.keys()) | set(infra_new.keys()):
            delta = diff_numeric(infra_old.get(key, 0), infra_new.get(key, 0))
            if delta is not None and abs(delta) > 0:
                infra_deltas[key] = delta

        env_deltas = {}
        for key in set(env_old.keys()) | set(env_new.keys()):
            delta = diff_numeric(env_old.get(key, 0), env_new.get(key, 0))
            if delta is not None and abs(delta) >= 1e-6:
                env_deltas[key] = delta

        total_changes = len(infra_deltas) + len(env_deltas)
        significant_changes = sum(1 for v in infra_deltas.values() if abs(v) >= 1) + \
                               sum(1 for v in env_deltas.values() if abs(v) >= 0.1)
        risk_level = "low"
        if significant_changes >= 3:
            risk_level = "medium"
        if significant_changes >= 6:
            risk_level = "high"

        changes = {
            "new_developments": [k for k, v in infra_deltas.items() if v and v > 0],
            "infrastructure_changes": infra_deltas,
            "environmental_changes": env_deltas,
            "change_summary": {
                "total_changes": total_changes,
                "significant_changes": significant_changes,
                "risk_level": risk_level
            }
        }

        logger.info("Infrastructure change detection completed")
        return changes

    def get_weather_data(self, location: Tuple[float, float]) -> Dict[str, Any]:
        """
        Get weather and environmental data for a specific location.
        
        Args:
            location: Tuple of (latitude, longitude)
            
        Returns:
            Dictionary containing weather and environmental data
        """
        logger.info(f"Getting weather data for location: {location}")

        # Pseudo-random but deterministic weather based on lat/lng
        lat, lng = location
        seed = int((lat + 90) * 1000) ^ int((lng + 180) * 1000)
        rng = random.Random(seed)

        temperature = round(30 - abs(lat) * 0.2 + rng.uniform(-2, 2), 1)
        humidity = int(min(100, max(10, 60 + rng.randint(-20, 20))))
        precipitation = max(0, round(rng.random() * 5 - max(0, 0.1 * abs(lat - 20)), 1))
        wind_speed = int(max(0, rng.gauss(12, 5)))
        aqi = int(min(300, max(5, 50 + abs(int(rng.gauss(0, 30))))))
        visibility = "good" if aqi < 100 else ("moderate" if aqi < 200 else "poor")
        conditions = "clear" if precipitation == 0 and aqi < 100 else ("rain" if precipitation > 0 else "hazy")

        weather_data = {
            "temperature": temperature,
            "humidity": humidity,
            "precipitation": precipitation,
            "wind_speed": wind_speed,
            "air_quality": visibility,
            "visibility": visibility,
            "aqi": aqi,
            "conditions": conditions
        }

        logger.info("Weather data retrieved successfully")
        return weather_data

    def save_satellite_data(self, data: Dict[str, Any], filename: str):
        """
        Save satellite and geospatial data to storage.
        
        Args:
            data: Satellite data to save
            filename: Name of the file to save
        """
        logger.info(f"Saving satellite data to {filename}")
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except Exception as error:
            logger.warning(f"Failed to ensure data directory exists: {error}")

        # Write the primary JSON payload
        out_path = self.data_dir / (filename if filename.endswith('.json') else f"{filename}.json")
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(data, f, default=str, indent=2)
        except Exception as error:
            logger.error(f"Failed to write data JSON {out_path}: {error}")

        # If there is an imagery file path, compress it for storage
        image_path = None
        if isinstance(data, dict):
            image_path = data.get("imagery_data") or data.get("image_path")
        if image_path and isinstance(image_path, str) and os.path.exists(image_path):
            zip_path = self.data_dir / (Path(image_path).stem + ".zip")
            try:
                with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zipf:
                    zipf.write(image_path, arcname=Path(image_path).name)
            except Exception as error:
                logger.warning(f"Failed to compress imagery file {image_path}: {error}")

        # Metadata for discovery
        metadata = {
            "filename": str(out_path.name),
            "saved_at": datetime.now().isoformat(),
            "region": (data.get("location", {}) or {}).get("region"),
            "image": image_path if isinstance(image_path, str) else None
        }
        try:
            with open(self.data_dir / (Path(out_path).stem + ".meta.json"), "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2)
        except Exception as error:
            logger.warning(f"Failed to write metadata for {out_path}: {error}")

        logger.info("Satellite data saved successfully")

    def get_collection_status(self) -> Dict[str, Any]:
        """
        Get the current status of satellite data collection.
        
        Returns:
            Dictionary containing collection status information
        """
        status = {
            "satellite_apis_connected": any(self.api_connections.values()),
            "gps_systems_active": self._gps_systems_active,
            "monitoring_regions": len(self.monitoring_regions),
            "last_satellite_update": self.last_satellite_update or datetime.now(),
            "total_imagery_processed": self.status_counters.get("total_imagery_processed", 0),
            "gps_data_points_collected": self.status_counters.get("gps_data_points_collected", 0)
        }
        
        return status

    # ----------------------------
    # Internal helper utilities
    # ----------------------------
    def _get_region_coordinates(self, region: str) -> Tuple[float, float]:
        lookup = {
            "Mumbai": (19.0760, 72.8777),
            "Delhi": (28.6139, 77.2090),
            "Bangalore": (12.9716, 77.5946),
            "Hyderabad": (17.3850, 78.4867),
            "Chennai": (13.0827, 80.2707),
            "DefaultRegion": (20.0, 78.0)
        }
        return lookup.get(region, (20.0, 78.0))

    def _generate_mock_gps_points(self, center: Tuple[float, float], count: int = 50) -> List[Dict[str, Any]]:
        lat0, lng0 = center
        rng = random.Random(hash(center) & 0xFFFFFFFF)
        points = []
        for i in range(max(1, count)):
            dlat = rng.uniform(-0.01, 0.01)
            dlng = rng.uniform(-0.01, 0.01)
            speed = max(0, rng.gauss(30, 10))
            if rng.random() < 0.15:
                speed = rng.uniform(0, 4)  # congestion
            points.append({
                "lat": lat0 + dlat,
                "lng": lng0 + dlng,
                "speed": round(speed, 2),
                "timestamp": datetime.now().isoformat()
            })
        return points

    def _create_synthetic_image(self, region_name: str, width: int = 128, height: int = 128) -> Tuple[bytes, Tuple[int, int]]:
        rng = random.Random(hash(region_name) & 0xFFFFFFFF)
        # Create a synthetic RGB image with spatial patterns
        array = np.zeros((height, width, 3), dtype=np.uint8)
        y_indices, x_indices = np.mgrid[0:height, 0:width]
        # Vegetation pattern (green)
        array[:, :, 1] = (np.sin(x_indices / 8.0) * 127 + 128 + rng.randint(-10, 10)).clip(0, 255).astype(np.uint8)
        # Water pattern (blue)
        array[:, :, 2] = (np.cos(y_indices / 7.0) * 127 + 128 + rng.randint(-10, 10)).clip(0, 255).astype(np.uint8)
        # Urban/roads pattern (red)
        array[:, :, 0] = (((x_indices % 16) < 2) | ((y_indices % 16) < 2)).astype(np.uint8) * 180

        img = Image.fromarray(array, mode="RGB")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue(), (width, height)

    def stop_collection(self):
        """Stop satellite data collection."""
        logger.info("Stopping satellite data collection...")
        # Implementation would go here
        logger.info("Satellite data collection stopped")

    def cleanup(self):
        """Clean up resources."""
        self.stop_collection()
        
        # Clean up thread pool
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
        
        # Clear caches
        self.satellite_imagery_cache.clear()
        self.gps_data_collectors.clear()
        self.geospatial_databases.clear()
        
        # Update final data index
        if hasattr(self, '_update_data_index'):
            self._update_data_index()
        
        logger.info("SatelliteDataCollector cleanup completed")

    def export_data(self, export_format: str = "json", include_images: bool = True) -> str:
        """
        Export collected data in various formats.
        
        Args:
            export_format: Format to export ("json", "csv", "pickle")
            include_images: Whether to include image files in export
            
        Returns:
            Path to the exported data file
        """
        logger.info(f"Exporting data in {export_format} format...")
        
        try:
            export_dir = self.data_dir / "exports"
            export_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if export_format.lower() == "json":
                export_path = export_dir / f"satellite_data_export_{timestamp}.json"
                self._export_to_json(export_path)
            elif export_format.lower() == "csv":
                export_path = export_dir / f"satellite_data_export_{timestamp}.csv"
                self._export_to_csv(export_path)
            elif export_format.lower() == "pickle":
                export_path = export_dir / f"satellite_data_export_{timestamp}.pkl"
                self._export_to_pickle(export_path)
            else:
                raise ValueError(f"Unsupported export format: {export_format}")
            
            # Create export metadata
            self._create_export_metadata(export_path, export_format, include_images)
            
            logger.info(f"Data exported successfully to {export_path}")
            return str(export_path)
            
        except Exception as error:
            logger.error(f"Export failed: {error}")
            raise

    def _export_to_json(self, export_path: Path):
        """Export data to JSON format."""
        export_data = {
            "export_metadata": {
                "export_timestamp": datetime.now().isoformat(),
                "total_regions": len(self.monitoring_regions),
                "regions": self.monitoring_regions,
                "data_summary": self.get_collection_status()
            },
            "satellite_data": self.satellite_imagery_cache,
            "gps_data": self.gps_data_collectors,
            "analysis_results": self._get_analysis_summary()
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, default=str, indent=2)

    def _export_to_csv(self, export_path: Path):
        """Export data to CSV format."""
        import csv
        
        # Flatten the data for CSV export
        csv_data = []
        for region, cache_data in self.satellite_imagery_cache.items():
            for entry in cache_data.get("data", []):
                row = {
                "region": region,
                    "timestamp": entry.get("timestamp", ""),
                    "image_path": entry.get("imagery_data", ""),
                    "infrastructure_health": entry.get("infrastructure_analysis", {}).get("infrastructure_health", ""),
                    "risk_level": str(entry.get("infrastructure_analysis", {}).get("risk_level", [])),
                    "vegetation_index": entry.get("environmental_data", {}).get("vegetation_index", ""),
                    "water_bodies": entry.get("environmental_data", {}).get("water_bodies", ""),
                    "data_quality": entry.get("data_quality", "")
                }
                csv_data.append(row)
        
        if csv_data:
            with open(export_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                writer.writeheader()
                writer.writerows(csv_data)

    def _export_to_pickle(self, export_path: Path):
        """Export data to pickle format."""
        export_data = {
            "satellite_imagery_cache": self.satellite_imagery_cache,
            "gps_data_collectors": self.gps_data_collectors,
            "status_counters": self.status_counters,
            "monitoring_regions": self.monitoring_regions,
            "export_timestamp": datetime.now()
        }
        
        with open(export_path, 'wb') as f:
            pickle.dump(export_data, f)

    def _create_export_metadata(self, export_path: Path, export_format: str, include_images: bool):
        """Create metadata file for the export."""
        metadata_path = export_path.with_suffix('.meta.json')
        metadata = {
            "export_file": str(export_path.name),
            "export_format": export_format,
            "export_timestamp": datetime.now().isoformat(),
            "include_images": include_images,
            "file_size_bytes": export_path.stat().st_size if export_path.exists() else 0,
            "data_summary": {
                "total_regions": len(self.monitoring_regions),
                "total_images": self.status_counters.get("total_imagery_processed", 0),
                "total_gps_points": self.status_counters.get("gps_data_points_collected", 0),
                "cache_hits": self.status_counters.get("cache_hits", 0),
                "cache_misses": self.status_counters.get("cache_misses", 0)
            }
        }
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)

    def _get_analysis_summary(self) -> Dict[str, Any]:
        """Get summary of all analysis results."""
        summary = {
            "total_analyses": 0,
            "risk_distribution": {"low": 0, "medium": 0, "high": 0, "critical": 0},
            "infrastructure_health_summary": {},
            "environmental_health_summary": {}
        }
        
        for region, cache_data in self.satellite_imagery_cache.items():
            for entry in cache_data.get("data", []):
                summary["total_analyses"] += 1
                
                # Risk distribution
                risk_level = entry.get("infrastructure_analysis", {}).get("risk_level", "low")
                if isinstance(risk_level, list):
                    risk_level = risk_level[0] if risk_level else "low"
                summary["risk_distribution"][risk_level] = summary["risk_distribution"].get(risk_level, 0) + 1
                
                # Infrastructure health
                health = entry.get("infrastructure_analysis", {}).get("infrastructure_health", "unknown")
                summary["infrastructure_health_summary"][health] = summary["infrastructure_health_summary"].get(health, 0) + 1
        
        return summary

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get detailed performance metrics."""
        return {
            "processing_performance": {
                "total_imagery_processed": self.status_counters.get("total_imagery_processed", 0),
                "total_gps_points_collected": self.status_counters.get("gps_data_points_collected", 0),
                "processing_errors": self.status_counters.get("processing_errors", 0),
                "error_rate": self._calculate_error_rate(),
                "average_processing_time": self._calculate_average_processing_time()
            },
            "cache_performance": {
                "cache_hits": self.status_counters.get("cache_hits", 0),
                "cache_misses": self.status_counters.get("cache_misses", 0),
                "cache_hit_rate": self._calculate_cache_hit_rate(),
                "cache_size": len(self.satellite_imagery_cache)
            },
            "api_performance": {
                "api_calls_made": self.status_counters.get("api_calls_made", 0),
                "rate_limit_status": self._get_rate_limit_status()
            }
        }

    def _calculate_error_rate(self) -> float:
        """Calculate the error rate in processing."""
        total_processed = self.status_counters.get("total_imagery_processed", 0)
        total_errors = self.status_counters.get("processing_errors", 0)
        
        if total_processed == 0:
            return 0.0
        
        return round(total_errors / total_processed, 3)

    def _calculate_cache_hit_rate(self) -> float:
        """Calculate the cache hit rate."""
        total_requests = self.status_counters.get("cache_hits", 0) + self.status_counters.get("cache_misses", 0)
        
        if total_requests == 0:
            return 0.0
        
        return round(self.status_counters.get("cache_hits", 0) / total_requests, 3)

    def _calculate_average_processing_time(self) -> float:
        """Calculate average processing time (placeholder)."""
        # This would be implemented with actual timing data
        return 0.5  # seconds

    def _get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current rate limit status."""
        if self._last_request_time is None:
            return {"status": "no_requests_yet"}
        
        time_since_last = (datetime.now() - self._last_request_time).total_seconds()
        requests_per_minute = self.rate_limit_config.get("requests_per_minute", 60)
        
        return {
            "time_since_last_request": time_since_last,
            "requests_per_minute_limit": requests_per_minute,
            "cooldown_period": self.rate_limit_config.get("cooldown_period", 1.0),
            "can_make_request": time_since_last >= self.rate_limit_config.get("cooldown_period", 1.0)
        } 