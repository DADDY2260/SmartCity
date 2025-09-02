"""
Sensor Data Collector

This module collects real-time data from IoT sensors and monitoring systems:
- Traffic sensors and vehicle counting systems
- Air quality monitors and environmental sensors
- Structural health monitoring sensors on bridges and roads
- Weather stations and climate monitoring devices
- Smart city sensors and IoT devices
- Vibration and movement sensors for infrastructure monitoring
"""

import asyncio
import json
import time
from typing import List, Dict, Any, Optional, Tuple, Union, Callable
from datetime import datetime, timedelta, timezone
from loguru import logger
import numpy as np
import serial
import paho.mqtt.client as mqtt
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import pickle
from dataclasses import dataclass, asdict
from enum import Enum
import warnings
import os
from pathlib import Path
import zipfile
import random
import math
import statistics
from collections import defaultdict, deque
import queue
import weakref

class SensorType(Enum):
    """Types of IoT sensors."""
    TRAFFIC = "traffic"
    AIR_QUALITY = "air_quality"
    STRUCTURAL = "structural"
    WEATHER = "weather"
    ENVIRONMENTAL = "environmental"
    SMART_CITY = "smart_city"
    VIBRATION = "vibration"
    MOVEMENT = "movement"

class SensorStatus(Enum):
    """Status levels for sensors."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    OFFLINE = "offline"
    ERROR = "error"
    CALIBRATING = "calibrating"

class DataQuality(Enum):
    """Quality levels for sensor data."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    UNRELIABLE = "unreliable"

class AlertSeverity(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

@dataclass
class SensorReading:
    """Structured sensor reading data."""
    sensor_id: str
    sensor_type: SensorType
    timestamp: datetime
    measurements: Dict[str, Union[float, int, str]]
    location: str
    status: SensorStatus
    quality_score: float
    calibration_status: str
    battery_level: Optional[float] = None
    signal_strength: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class SensorAlert:
    """Structured sensor alert data."""
    alert_id: str
    sensor_id: str
    alert_type: str
    severity: AlertSeverity
    message: str
    timestamp: datetime
    data: Dict[str, Any]
    acknowledged: bool = False
    resolved: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class SensorHealth:
    """Sensor health metrics."""
    sensor_id: str
    uptime_percentage: float
    error_rate: float
    response_time_ms: float
    last_maintenance: datetime
    next_maintenance: datetime
    overall_health_score: float
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class SensorDataCollector:
    """
    Collects real-time data from IoT sensors and monitoring systems for infrastructure analysis.
    
    This class handles:
    - Real-time sensor data collection and processing
    - IoT device management and communication
    - Sensor calibration and data validation
    - Real-time monitoring and alerting
    - Sensor network management and optimization
    - Infrastructure health monitoring through sensors
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the sensor data collector.
        
        Args:
            config: Configuration dictionary containing sensor settings
                    Example: {
                        "traffic_sensors": ["sensor1_ip", "sensor2_ip"],
                        "air_quality_sensors": ["aq_sensor1", "aq_sensor2"],
                        "structural_sensors": ["bridge_sensor1", "road_sensor1"],
                        "mqtt_broker": "localhost:1883",
                        "data_collection_interval": 30,
                        "enable_parallel_processing": True,
                        "max_workers": 8,
                        "cache_size_limit": 10000,
                        "data_retention_days": 90,
                        "alert_thresholds": {...},
                        "calibration_schedule": {...},
                        "enable_data_compression": True,
                        "enable_real_time_analysis": True,
                        "max_alert_history": 1000,
                        "health_check_interval": 300
                    }
        """
        self.config = config
        self.traffic_sensors = config.get("traffic_sensors", [])
        self.air_quality_sensors = config.get("air_quality_sensors", [])
        self.structural_sensors = config.get("structural_sensors", [])
        self.mqtt_broker = config.get("mqtt_broker", "localhost:1883")
        self.data_collection_interval = config.get("data_collection_interval", 30)
        
        # Enhanced configuration options
        self.enable_parallel_processing = config.get("enable_parallel_processing", True)
        self.max_workers = config.get("max_workers", 8)
        self.cache_size_limit = config.get("cache_size_limit", 10000)
        self.data_retention_days = config.get("data_retention_days", 90)
        self.enable_data_compression = config.get("enable_data_compression", True)
        self.enable_real_time_analysis = config.get("enable_real_time_analysis", True)
        self.max_alert_history = config.get("max_alert_history", 1000)
        self.health_check_interval = config.get("health_check_interval", 300)
        
        # Initialize sensor data processing parameters
        self.sensor_data_cache = {}
        self.active_sensors = {}
        self.mqtt_client = None
        
        # Enhanced state management
        self._processing_lock = threading.Lock()
        self._cache_metadata = {}
        self._last_request_time = None
        self._rate_limit_config = {
            "requests_per_minute": config.get("rate_limit_rpm", 120),
            "burst_limit": int(config.get("rate_limit_rpm", 120) * 0.2),
            "cooldown_period": 60.0 / config.get("rate_limit_rpm", 120)
        }
        
        # Data collection tracking
        self.collection_active = False
        self.total_sensor_readings = 0
        self.active_alerts = deque(maxlen=self.max_alert_history)
        self.last_collection_time = None
        
        # Enhanced status counters
        self.status_counters = {
            "total_sensor_readings": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "processing_errors": 0,
            "alerts_generated": 0,
            "calibrations_performed": 0,
            "maintenance_events": 0,
            "data_quality_issues": 0,
            "successful_connections": 0,
            "failed_connections": 0
        }
        
        # Data directory management
        self.data_dir = Path(config.get("data_dir", "data/sensors")).resolve()
        self._setup_directory_structure()
        
        # Initialize thread pool for parallel processing
        self._executor = ThreadPoolExecutor(max_workers=self.max_workers) if self.enable_parallel_processing else None
        
        # Sensor health monitoring
        self.sensor_health_registry = {}
        self.calibration_schedule = config.get("calibration_schedule", {})
        self.alert_thresholds = config.get("alert_thresholds", {})
        
        # Real-time analysis queue
        self.analysis_queue = queue.Queue(maxsize=1000)
        self.analysis_worker = None
        
        logger.info(f"SensorDataCollector initialized with {len(self.traffic_sensors)} traffic sensors")
        logger.info(f"Parallel processing: {'enabled' if self.enable_parallel_processing else 'disabled'}")
        logger.info(f"Cache size limit: {self.cache_size_limit}")
        logger.info(f"Real-time analysis: {'enabled' if self.enable_real_time_analysis else 'disabled'}")

    def _setup_directory_structure(self):
        """Create enhanced directory structure for data organization."""
        try:
            # Main directories
            self.data_dir.mkdir(parents=True, exist_ok=True)
            
            # Subdirectories for different data types
            (self.data_dir / "traffic").mkdir(exist_ok=True)
            (self.data_dir / "air_quality").mkdir(exist_ok=True)
            (self.data_dir / "structural").mkdir(exist_ok=True)
            (self.data_dir / "weather").mkdir(exist_ok=True)
            (self.data_dir / "analysis").mkdir(exist_ok=True)
            (self.data_dir / "metadata").mkdir(exist_ok=True)
            (self.data_dir / "cache").mkdir(exist_ok=True)
            (self.data_dir / "exports").mkdir(exist_ok=True)
            (self.data_dir / "logs").mkdir(exist_ok=True)
            (self.data_dir / "calibration").mkdir(exist_ok=True)
            (self.data_dir / "health").mkdir(exist_ok=True)
            (self.data_dir / "alerts").mkdir(exist_ok=True)
            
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
                    "total_sensors": len(self.traffic_sensors) + len(self.air_quality_sensors) + len(self.structural_sensors),
                    "sensor_types": {
                        "traffic": len(self.traffic_sensors),
                        "air_quality": len(self.air_quality_sensors),
                        "structural": len(self.structural_sensors)
                    },
                    "data_types": ["traffic", "air_quality", "structural", "weather", "analysis"],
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
                for subdir in ["traffic", "air_quality", "structural", "weather", "analysis"]:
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
        Start collecting data from all configured sensors.
        
        This method:
        1. Connects to all IoT sensors and devices
        2. Sets up real-time data streaming
        3. Initializes sensor monitoring and alerting
        4. Begins continuous data collection
        """
        logger.info("Starting sensor data collection...")
        
        # Initialize sensor connections
        await self._initialize_sensor_connections()
        await self._setup_mqtt_client()
        await self._initialize_sensor_monitoring()
        
        # Start continuous monitoring
        await self._start_traffic_sensor_monitoring()
        await self._start_air_quality_monitoring()
        await self._start_structural_monitoring()
        
        self.collection_active = True
        logger.info("Sensor data collection started successfully")

    async def get_latest_data(self) -> List[Dict[str, Any]]:
        """
        Get the latest sensor data from all connected devices with enhanced parallel processing.
        
        Returns:
            List of sensor data entries with real-time measurements.
            Each entry contains: sensor_id, sensor_type, measurements, timestamp, location
        """
        logger.info("Collecting latest sensor data...")
        timestamp = datetime.now()
        
        # Check cache first for recent data
        cached_results = self._get_cached_data(timestamp)
        if cached_results:
            logger.info(f"Returning {len(cached_results)} cached results")
            return cached_results
        
        # Collect data in parallel if enabled
        if self.enable_parallel_processing and self._executor:
            try:
                # Create tasks for parallel processing
                tasks = []
                
                # Traffic sensor data collection task
                if self.traffic_sensors:
                    task = self._executor.submit(self._collect_traffic_sensor_data_sync)
                    tasks.append(("traffic", task))
                
                # Air quality sensor data collection task
                if self.air_quality_sensors:
                    task = self._executor.submit(self._collect_air_quality_sensor_data_sync)
                    tasks.append(("air_quality", task))
                
                # Structural sensor data collection task
                if self.structural_sensors:
                    task = self._executor.submit(self._collect_structural_sensor_data_sync)
                    tasks.append(("structural", task))
                
                # Collect results as they complete
                all_sensor_data = []
                for data_type, task in tasks:
                    try:
                        result = task.result(timeout=30)  # 30 second timeout
                        if result:
                            all_sensor_data.extend(result)
                            logger.info(f"Collected {len(result)} {data_type} sensor readings")
                    except Exception as error:
                        logger.error(f"Error collecting {data_type} sensor data: {error}")
                        self.status_counters["processing_errors"] += 1
                
            except Exception as error:
                logger.error(f"Parallel processing failed, falling back to sequential: {error}")
                all_sensor_data = await self._collect_data_sequentially()
        else:
            # Sequential processing
            all_sensor_data = await self._collect_data_sequentially()
        
        # Process and validate sensor readings
        validated_data = self._validate_sensor_readings(all_sensor_data)
        
        # Aggregate sensor data by location
        aggregated_data = self._aggregate_sensor_data_by_location(validated_data)
        
        # Perform real-time analysis
        analyzed_data = self._analyze_sensor_data(aggregated_data)
        
        # Update statistics and cache
        self._update_statistics(analyzed_data)
        self._update_cache(analyzed_data, timestamp)
        self._update_data_index()
        
        # Queue data for real-time analysis if enabled
        if self.enable_real_time_analysis:
            self._queue_for_analysis(analyzed_data)
        
        self.last_collection_time = timestamp
        self.total_sensor_readings += len(analyzed_data)
        
        logger.info(f"Successfully collected and processed {len(analyzed_data)} sensor readings")
        return analyzed_data

    async def _collect_data_sequentially(self) -> List[Dict[str, Any]]:
        """Collect data sequentially as fallback."""
        all_sensor_data = []
        
        # Collect from traffic sensors
        traffic_data = await self._collect_traffic_sensor_data()
        all_sensor_data.extend(traffic_data)
        
        # Collect from air quality sensors
        air_quality_data = await self._collect_air_quality_sensor_data()
        all_sensor_data.extend(air_quality_data)
        
        # Collect from structural sensors
        structural_data = await self._collect_structural_sensor_data()
        all_sensor_data.extend(structural_data)
        
        return all_sensor_data

    def _collect_traffic_sensor_data_sync(self) -> List[Dict[str, Any]]:
        """Synchronous traffic sensor data collection for parallel processing."""
        try:
            # This would be implemented with actual sensor communication
            # For now, return simulated data
            return self._generate_simulated_traffic_data()
        except Exception as error:
            logger.error(f"Error in synchronous traffic collection: {error}")
            return []

    def _collect_air_quality_sensor_data_sync(self) -> List[Dict[str, Any]]:
        """Synchronous air quality sensor data collection for parallel processing."""
        try:
            # This would be implemented with actual sensor communication
            # For now, return simulated data
            return self._generate_simulated_air_quality_data()
        except Exception as error:
            logger.error(f"Error in synchronous air quality collection: {error}")
            return []

    def _collect_structural_sensor_data_sync(self) -> List[Dict[str, Any]]:
        """Synchronous structural sensor data collection for parallel processing."""
        try:
            # This would be implemented with actual sensor communication
            # For now, return simulated data
            return self._generate_simulated_structural_data()
        except Exception as error:
            logger.error(f"Error in synchronous structural collection: {error}")
            return []

    def _get_cached_data(self, timestamp: datetime) -> Optional[List[Dict[str, Any]]]:
        """Get cached data if it's recent enough."""
        cache_key = f"sensor_data_{timestamp.strftime('%Y%m%d_%H')}"
        if cache_key in self.sensor_data_cache:
            cached_time = self.sensor_data_cache[cache_key].get("timestamp")
            if cached_time and (timestamp - cached_time).total_seconds() < 300:  # 5 minute cache
                self.status_counters["cache_hits"] += 1
                return self.sensor_data_cache[cache_key].get("data", [])
        
        self.status_counters["cache_misses"] += 1
        return None

    def _update_cache(self, results: List[Dict[str, Any]], timestamp: datetime):
        """Update the cache with new results."""
        cache_key = f"sensor_data_{timestamp.strftime('%Y%m%d_%H')}"
        
        # Implement LRU cache eviction
        if len(self.sensor_data_cache) >= self.cache_size_limit:
            # Remove oldest cache entries
            oldest_keys = sorted(self.sensor_data_cache.keys(), 
                               key=lambda k: self.sensor_data_cache[k].get("timestamp", datetime.min))[:len(self.sensor_data_cache) // 2]
            for key in oldest_keys:
                del self.sensor_data_cache[key]
        
        self.sensor_data_cache[cache_key] = {
            "timestamp": timestamp,
            "data": results
        }

    def _update_statistics(self, analyzed_data: List[Dict[str, Any]]):
        """Update collection statistics."""
        with self._processing_lock:
            self.last_collection_time = datetime.now()
            self.total_sensor_readings += len(analyzed_data)

    def _queue_for_analysis(self, data: List[Dict[str, Any]]):
        """Queue data for real-time analysis."""
        try:
            for item in data:
                if not self.analysis_queue.full():
                    self.analysis_queue.put_nowait(item)
                else:
                    logger.warning("Analysis queue is full, dropping data")
                    break
        except Exception as error:
            logger.error(f"Error queuing data for analysis: {error}")

    def _generate_simulated_traffic_data(self) -> List[Dict[str, Any]]:
        """Generate simulated traffic sensor data for testing."""
        traffic_data = []
        
        for sensor_id in self.traffic_sensors:
            # Simulate traffic sensor data with realistic patterns
            base_time = datetime.now()
            for i in range(5):  # Generate 5 readings per sensor
                timestamp = base_time - timedelta(minutes=i*5)
                
                # Simulate realistic traffic patterns
                hour = timestamp.hour
                if 7 <= hour <= 9 or 17 <= hour <= 19:  # Rush hours
                    vehicle_count = random.randint(200, 800)
                    avg_speed = random.uniform(15, 35)
                    congestion_level = random.uniform(0.6, 0.9)
                else:  # Off-peak hours
                    vehicle_count = random.randint(50, 300)
                    avg_speed = random.uniform(40, 70)
                    congestion_level = random.uniform(0.1, 0.4)
                
                sensor_data = {
                    "sensor_id": sensor_id,
                    "sensor_type": "traffic",
                    "timestamp": timestamp,
                    "measurements": {
                        "vehicle_count": vehicle_count,
                        "average_speed": round(avg_speed, 2),
                        "congestion_level": round(congestion_level, 3),
                        "traffic_flow": round(random.uniform(0.3, 0.8), 3),
                        "pedestrian_count": random.randint(10, 100),
                        "bicycle_count": random.randint(5, 50)
                    },
                    "location": f"Location_{sensor_id}",
                    "status": "active",
                    "quality_score": random.uniform(0.8, 1.0),
                    "calibration_status": "calibrated",
                    "battery_level": random.uniform(0.7, 1.0),
                    "signal_strength": random.uniform(0.8, 1.0)
                }
                traffic_data.append(sensor_data)
        
        return traffic_data

    def _generate_simulated_air_quality_data(self) -> List[Dict[str, Any]]:
        """Generate simulated air quality sensor data for testing."""
        air_quality_data = []
        
        for sensor_id in self.air_quality_sensors:
            # Simulate air quality sensor data with realistic patterns
            base_time = datetime.now()
            for i in range(5):  # Generate 5 readings per sensor
                timestamp = base_time - timedelta(minutes=i*5)
                
                # Simulate realistic air quality patterns (worse during rush hours)
                hour = timestamp.hour
                if 7 <= hour <= 9 or 17 <= hour <= 19:  # Rush hours
                    pm25_multiplier = random.uniform(1.5, 2.5)
                    co_multiplier = random.uniform(1.8, 3.0)
                else:  # Off-peak hours
                    pm25_multiplier = random.uniform(0.8, 1.2)
                    co_multiplier = random.uniform(0.6, 1.1)
                
                sensor_data = {
                    "sensor_id": sensor_id,
                    "sensor_type": "air_quality",
                    "timestamp": timestamp,
                    "measurements": {
                        "pm25": round(random.uniform(10, 50) * pm25_multiplier, 2),
                        "pm10": round(random.uniform(20, 100) * pm25_multiplier, 2),
                        "co": round(random.uniform(1, 8) * co_multiplier, 2),
                        "no2": round(random.uniform(10, 40) * pm25_multiplier, 2),
                        "o3": round(random.uniform(20, 80), 2),
                        "so2": round(random.uniform(5, 25), 2),
                        "temperature": round(random.uniform(15, 35), 1),
                        "humidity": round(random.uniform(40, 80), 1)
                    },
                    "location": f"Location_{sensor_id}",
                    "status": "active",
                    "quality_score": random.uniform(0.85, 1.0),
                    "calibration_status": "calibrated",
                    "battery_level": random.uniform(0.8, 1.0),
                    "signal_strength": random.uniform(0.9, 1.0)
                }
                air_quality_data.append(sensor_data)
        
        return air_quality_data

    def _generate_simulated_structural_data(self) -> List[Dict[str, Any]]:
        """Generate simulated structural sensor data for testing."""
        structural_data = []
        
        for sensor_id in self.structural_sensors:
            # Simulate structural sensor data with realistic patterns
            base_time = datetime.now()
            for i in range(5):  # Generate 5 readings per sensor
                timestamp = base_time - timedelta(minutes=i*5)
                
                # Simulate realistic structural patterns
                sensor_data = {
                    "sensor_id": sensor_id,
                    "sensor_type": "structural",
                    "timestamp": timestamp,
                    "measurements": {
                        "vibration": round(random.uniform(0.01, 0.5), 4),
                        "deformation": round(random.uniform(0.001, 0.01), 5),
                        "stress": round(random.uniform(0.2, 0.8), 3),
                        "strain": round(random.uniform(0.001, 0.005), 5),
                        "temperature": round(random.uniform(15, 35), 1),
                        "humidity": round(random.uniform(40, 80), 1),
                        "pressure": round(random.uniform(1000, 1020), 1),
                        "tilt": round(random.uniform(-0.5, 0.5), 3)
                    },
                    "location": f"Location_{sensor_id}",
                    "status": "active",
                    "quality_score": random.uniform(0.9, 1.0),
                    "calibration_status": "calibrated",
                    "battery_level": random.uniform(0.9, 1.0),
                    "signal_strength": random.uniform(0.95, 1.0)
                }
                structural_data.append(sensor_data)
        
        return structural_data

    async def _initialize_sensor_connections(self):
        """Initialize connections to all configured sensors."""
        logger.info("Initializing sensor connections...")
        
        # Implement traffic sensor connections
        await self._initialize_traffic_sensors()
        
        # Set up air quality sensor access
        await self._initialize_air_quality_sensors()
        
        # Configure structural monitoring sensors
        await self._initialize_structural_sensors()
        
        # Set up sensor authentication and security
        await self._setup_sensor_authentication()

    async def _initialize_traffic_sensors(self):
        """Initialize traffic sensor connections."""
        for sensor_id in self.traffic_sensors:
            try:
                # In a real implementation, you would establish network connections
                # For now, we'll simulate the connection
                self.active_sensors[sensor_id] = {
                    "type": "traffic",
                    "connected": True,
                    "last_seen": datetime.now(),
                    "status": "active"
                }
                logger.info(f"Traffic sensor {sensor_id} connected")
            except Exception as e:
                logger.error(f"Failed to connect to traffic sensor {sensor_id}: {e}")

    async def _initialize_air_quality_sensors(self):
        """Initialize air quality sensor connections."""
        for sensor_id in self.air_quality_sensors:
            try:
                # In a real implementation, you would establish network connections
                # For now, we'll simulate the connection
                self.active_sensors[sensor_id] = {
                    "type": "air_quality",
                    "connected": True,
                    "last_seen": datetime.now(),
                    "status": "active"
                }
                logger.info(f"Air quality sensor {sensor_id} connected")
            except Exception as e:
                logger.error(f"Failed to connect to air quality sensor {sensor_id}: {e}")

    async def _initialize_structural_sensors(self):
        """Initialize structural monitoring sensor connections."""
        for sensor_id in self.structural_sensors:
            try:
                # In a real implementation, you would establish network connections
                # For now, we'll simulate the connection
                self.active_sensors[sensor_id] = {
                    "type": "structural",
                    "connected": True,
                    "last_seen": datetime.now(),
                    "status": "active"
                }
                logger.info(f"Structural sensor {sensor_id} connected")
            except Exception as e:
                logger.error(f"Failed to connect to structural sensor {sensor_id}: {e}")

    async def _setup_sensor_authentication(self):
        """Set up sensor authentication and security."""
        try:
            # In a real implementation, you would set up authentication tokens
            # For now, we'll simulate the setup
            logger.info("Sensor authentication configured")
        except Exception as e:
            logger.error(f"Failed to set up sensor authentication: {e}")

    async def _setup_mqtt_client(self):
        """Set up MQTT client for sensor data communication."""
        try:
            # Configure MQTT broker connection
            broker_host, broker_port = self.mqtt_broker.split(":")
            broker_port = int(broker_port)
            
            # Set up topic subscriptions for sensor data
            self.mqtt_client = mqtt.Client()
            self.mqtt_client.on_connect = self._on_mqtt_connect
            self.mqtt_client.on_message = self._on_mqtt_message
            
            # Initialize message handling callbacks
            self.mqtt_client.connect(broker_host, broker_port, 60)
            
            # Configure QoS and reliability settings
            self.mqtt_client.subscribe("sensors/+/data", qos=1)
            self.mqtt_client.subscribe("sensors/+/status", qos=1)
            
            self.mqtt_client.loop_start()
            logger.info(f"MQTT client connected to {self.mqtt_broker}")
            
        except Exception as e:
            logger.error(f"Failed to set up MQTT client: {e}")

    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """Handle MQTT connection events."""
        if rc == 0:
            logger.info("MQTT client connected successfully")
        else:
            logger.error(f"MQTT connection failed with code {rc}")

    def _on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages."""
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode())
            
            # Process sensor data based on topic
            if "data" in topic:
                self._process_sensor_data(payload)
            elif "status" in topic:
                self._process_sensor_status(payload)
                
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    def _process_sensor_data(self, data: Dict[str, Any]):
        """Process incoming sensor data."""
        sensor_id = data.get("sensor_id")
        if sensor_id:
            self.sensor_data_cache[sensor_id] = {
                "data": data,
                "timestamp": datetime.now(),
                "processed": False
            }

    def _process_sensor_status(self, status: Dict[str, Any]):
        """Process sensor status updates."""
        sensor_id = status.get("sensor_id")
        if sensor_id and sensor_id in self.active_sensors:
            self.active_sensors[sensor_id].update(status)

    async def _initialize_sensor_monitoring(self):
        """Initialize sensor monitoring and alerting systems."""
        logger.info("Initializing sensor monitoring...")
        
        # Set up sensor health monitoring
        await self._setup_sensor_health_monitoring()
        
        # Configure alert thresholds for each sensor type
        await self._configure_alert_thresholds()
        
        # Initialize data validation and quality checks
        await self._setup_data_validation()
        
        # Set up sensor calibration monitoring
        await self._setup_calibration_monitoring()

    async def _setup_sensor_health_monitoring(self):
        """Set up sensor health monitoring."""
        try:
            # In a real implementation, you would set up health check endpoints
            # For now, we'll simulate the setup
            logger.info("Sensor health monitoring configured")
        except Exception as e:
            logger.error(f"Failed to set up sensor health monitoring: {e}")

    async def _configure_alert_thresholds(self):
        """Configure alert thresholds for each sensor type."""
        try:
            # Set up thresholds for different sensor types
            self.alert_thresholds = {
                "traffic": {
                    "congestion_level": 0.8,
                    "vehicle_count": 1000,
                    "speed_threshold": 20
                },
                "air_quality": {
                    "pm25_threshold": 35,
                    "pm10_threshold": 150,
                    "co_threshold": 9
                },
                "structural": {
                    "vibration_threshold": 0.5,
                    "deformation_threshold": 0.01,
                    "stress_threshold": 0.8
                }
            }
            logger.info("Alert thresholds configured")
        except Exception as e:
            logger.error(f"Failed to configure alert thresholds: {e}")

    async def _setup_data_validation(self):
        """Initialize data validation and quality checks."""
        try:
            # Set up validation rules for different sensor types
            self.validation_rules = {
                "traffic": {"min_value": 0, "max_value": 10000},
                "air_quality": {"min_value": 0, "max_value": 1000},
                "structural": {"min_value": -10, "max_value": 10}
            }
            logger.info("Data validation rules configured")
        except Exception as e:
            logger.error(f"Failed to set up data validation: {e}")

    async def _setup_calibration_monitoring(self):
        """Set up sensor calibration monitoring."""
        try:
            # In a real implementation, you would set up calibration schedules
            # For now, we'll simulate the setup
            logger.info("Sensor calibration monitoring configured")
        except Exception as e:
            logger.error(f"Failed to set up calibration monitoring: {e}")

    async def _start_traffic_sensor_monitoring(self):
        """Start monitoring traffic sensors."""
        logger.info("Starting traffic sensor monitoring...")
        
        # Implement sensor-specific traffic monitoring
        for sensor_id in self.traffic_sensors:
            if sensor_id in self.active_sensors:
                # Set up vehicle counting for this sensor
                await self._setup_vehicle_counting(sensor_id)
                
                # Configure speed and congestion monitoring
                await self._setup_traffic_monitoring(sensor_id)

    async def _setup_vehicle_counting(self, sensor_id: str):
        """Set up vehicle counting for a traffic sensor."""
        try:
            # In a real implementation, you would configure counting algorithms
            # For now, we'll simulate the setup
            logger.info(f"Vehicle counting configured for sensor {sensor_id}")
        except Exception as e:
            logger.error(f"Failed to set up vehicle counting for {sensor_id}: {e}")

    async def _setup_traffic_monitoring(self, sensor_id: str):
        """Configure speed and congestion monitoring for a traffic sensor."""
        try:
            # In a real implementation, you would configure monitoring parameters
            # For now, we'll simulate the setup
            logger.info(f"Traffic monitoring configured for sensor {sensor_id}")
        except Exception as e:
            logger.error(f"Failed to set up traffic monitoring for {sensor_id}: {e}")

    async def _start_air_quality_monitoring(self):
        """Start monitoring air quality sensors."""
        logger.info("Starting air quality monitoring...")
        
        # Implement sensor-specific air quality monitoring
        for sensor_id in self.air_quality_sensors:
            if sensor_id in self.active_sensors:
                # Set up pollutant level monitoring
                await self._setup_pollutant_monitoring(sensor_id)
                
                # Configure environmental impact assessment
                await self._setup_environmental_assessment(sensor_id)

    async def _setup_pollutant_monitoring(self, sensor_id: str):
        """Set up pollutant level monitoring for an air quality sensor."""
        try:
            # In a real implementation, you would configure monitoring parameters
            # For now, we'll simulate the setup
            logger.info(f"Pollutant monitoring configured for sensor {sensor_id}")
        except Exception as e:
            logger.error(f"Failed to set up pollutant monitoring for {sensor_id}: {e}")

    async def _setup_environmental_assessment(self, sensor_id: str):
        """Configure environmental impact assessment for an air quality sensor."""
        try:
            # In a real implementation, you would configure assessment parameters
            # For now, we'll simulate the setup
            logger.info(f"Environmental assessment configured for sensor {sensor_id}")
        except Exception as e:
            logger.error(f"Failed to set up environmental assessment for {sensor_id}: {e}")

    async def _start_structural_monitoring(self):
        """Start monitoring structural sensors."""
        logger.info("Starting structural monitoring...")
        
        # Implement sensor-specific structural monitoring
        for sensor_id in self.structural_sensors:
            if sensor_id in self.active_sensors:
                # Set up vibration and deformation monitoring
                await self._setup_vibration_monitoring(sensor_id)
                
                # Configure structural health assessment
                await self._setup_structural_assessment(sensor_id)

    async def _setup_vibration_monitoring(self, sensor_id: str):
        """Set up vibration and deformation monitoring for a structural sensor."""
        try:
            # In a real implementation, you would configure monitoring parameters
            # For now, we'll simulate the setup
            logger.info(f"Vibration monitoring configured for sensor {sensor_id}")
        except Exception as e:
            logger.error(f"Failed to set up vibration monitoring for {sensor_id}: {e}")

    async def _setup_structural_assessment(self, sensor_id: str):
        """Configure structural health assessment for a structural sensor."""
        try:
            # In a real implementation, you would configure assessment parameters
            # For now, we'll simulate the setup
            logger.info(f"Structural assessment configured for sensor {sensor_id}")
        except Exception as e:
            logger.error(f"Failed to set up structural assessment for {sensor_id}: {e}")

    async def _collect_traffic_sensor_data(self) -> List[Dict[str, Any]]:
        """Collect data from traffic sensors."""
        traffic_data = []
        
        for sensor_id in self.traffic_sensors:
            if sensor_id in self.active_sensors:
                # Simulate traffic sensor data
                sensor_data = {
                    "sensor_id": sensor_id,
                    "sensor_type": "traffic",
                    "timestamp": datetime.now(),
                    "measurements": {
                        "vehicle_count": np.random.randint(50, 500),
                        "average_speed": np.random.uniform(20, 60),
                        "congestion_level": np.random.uniform(0.1, 0.9),
                        "traffic_flow": np.random.uniform(0.3, 0.8)
                    },
                    "location": f"Location_{sensor_id}",
                    "status": "active"
                }
                traffic_data.append(sensor_data)
        
        return traffic_data

    async def _collect_air_quality_sensor_data(self) -> List[Dict[str, Any]]:
        """Collect data from air quality sensors."""
        air_quality_data = []
        
        for sensor_id in self.air_quality_sensors:
            if sensor_id in self.active_sensors:
                # Simulate air quality sensor data
                sensor_data = {
                    "sensor_id": sensor_id,
                    "sensor_type": "air_quality",
                    "timestamp": datetime.now(),
                    "measurements": {
                        "pm25": np.random.uniform(10, 50),
                        "pm10": np.random.uniform(20, 100),
                        "co": np.random.uniform(1, 8),
                        "no2": np.random.uniform(10, 40),
                        "o3": np.random.uniform(20, 80)
                    },
                    "location": f"Location_{sensor_id}",
                    "status": "active"
                }
                air_quality_data.append(sensor_data)
        
        return air_quality_data

    async def _collect_structural_sensor_data(self) -> List[Dict[str, Any]]:
        """Collect data from structural sensors."""
        structural_data = []
        
        for sensor_id in self.structural_sensors:
            if sensor_id in self.active_sensors:
                # Simulate structural sensor data
                sensor_data = {
                    "sensor_id": sensor_id,
                    "sensor_type": "structural",
                    "timestamp": datetime.now(),
                    "measurements": {
                        "vibration": np.random.uniform(0.01, 0.5),
                        "deformation": np.random.uniform(0.001, 0.01),
                        "stress": np.random.uniform(0.2, 0.8),
                        "temperature": np.random.uniform(15, 35),
                        "humidity": np.random.uniform(40, 80)
                    },
                    "location": f"Location_{sensor_id}",
                    "status": "active"
                }
                structural_data.append(sensor_data)
        
        return structural_data

    def _validate_sensor_readings(self, sensor_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate sensor readings for quality and consistency."""
        validated_data = []
        
        for data in sensor_data:
            sensor_type = data.get("sensor_type")
            measurements = data.get("measurements", {})
            
            # Check sensor data ranges and limits
            if self._check_data_ranges(sensor_type, measurements):
                # Validate data consistency and reliability
                if self._check_data_consistency(data):
                    # Detect sensor malfunctions or errors
                    if not self._detect_sensor_malfunction(data):
                        # Perform data quality assessment
                        quality_score = self._assess_data_quality(data)
                        data["quality_score"] = quality_score
                        validated_data.append(data)
                    else:
                        logger.warning(f"Sensor malfunction detected for {data.get('sensor_id')}")
                else:
                    logger.warning(f"Data consistency check failed for {data.get('sensor_id')}")
            else:
                logger.warning(f"Data range check failed for {data.get('sensor_id')}")
        
        return validated_data

    def _check_data_ranges(self, sensor_type: str, measurements: Dict[str, Any]) -> bool:
        """Check if sensor data is within expected ranges."""
        if sensor_type not in self.validation_rules:
            return True
        
        rules = self.validation_rules[sensor_type]
        for key, value in measurements.items():
            if isinstance(value, (int, float)):
                if value < rules["min_value"] or value > rules["max_value"]:
                    return False
        
        return True

    def _check_data_consistency(self, data: Dict[str, Any]) -> bool:
        """Check data consistency and reliability."""
        # Simple consistency check - in real implementation, you'd use more sophisticated methods
        measurements = data.get("measurements", {})
        if not measurements:
            return False
        
        # Check if all measurements are numeric
        for value in measurements.values():
            if not isinstance(value, (int, float)):
                return False
        
        return True

    def _detect_sensor_malfunction(self, data: Dict[str, Any]) -> bool:
        """Detect sensor malfunctions or errors."""
        # Simple malfunction detection - in real implementation, you'd use more sophisticated methods
        measurements = data.get("measurements", {})
        
        # Check for extreme values that might indicate malfunction
        for key, value in measurements.items():
            if isinstance(value, (int, float)):
                if abs(value) > 1000:  # Arbitrary threshold
                    return True
        
        return False

    def _assess_data_quality(self, data: Dict[str, Any]) -> float:
        """Assess the quality of sensor data."""
        # Simple quality assessment - in real implementation, you'd use more sophisticated methods
        quality_score = 1.0
        
        # Reduce score for missing measurements
        measurements = data.get("measurements", {})
        if len(measurements) < 3:
            quality_score -= 0.2
        
        # Reduce score for old data
        timestamp = data.get("timestamp")
        if timestamp:
            age = (datetime.now() - timestamp).total_seconds()
            if age > 300:  # 5 minutes
                quality_score -= 0.1
        
        return max(0.0, quality_score)

    def _aggregate_sensor_data_by_location(self, sensor_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Aggregate sensor data by location."""
        location_data = {}
        
        for data in sensor_data:
            location = data.get("location", "Unknown")
            if location not in location_data:
                location_data[location] = []
            location_data[location].append(data)
        
        aggregated_data = []
        for location, data_list in location_data.items():
            aggregated_entry = {
                "location": location,
                "sensor_count": len(data_list),
                "sensor_types": list(set(d.get("sensor_type") for d in data_list)),
                "timestamp": datetime.now(),
                "data": data_list
            }
            aggregated_data.append(aggregated_entry)
        
        return aggregated_data

    def _analyze_sensor_data(self, aggregated_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze aggregated sensor data."""
        analyzed_data = []
        
        for location_data in aggregated_data:
            location = location_data["location"]
            sensors = location_data["data"]
            
            # Analyze traffic flow patterns from sensor data
            traffic_analysis = self._analyze_traffic_patterns(sensors)
            
            # Analyze air quality patterns and trends
            air_quality_analysis = self._analyze_air_quality_patterns(sensors)
            
            # Analyze structural health from sensor data
            structural_analysis = self._analyze_structural_health(sensors)
            
            analyzed_entry = {
                "location": location,
                "timestamp": datetime.now(),
                "traffic_analysis": traffic_analysis,
                "air_quality_analysis": air_quality_analysis,
                "structural_analysis": structural_analysis,
                "overall_health_score": self._calculate_overall_health_score(
                    traffic_analysis, air_quality_analysis, structural_analysis
                )
            }
            analyzed_data.append(analyzed_entry)
        
        return analyzed_data

    def _analyze_traffic_patterns(self, sensors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze traffic flow patterns from sensor data."""
        traffic_sensors = [s for s in sensors if s.get("sensor_type") == "traffic"]
        
        if not traffic_sensors:
            return {"status": "no_traffic_data"}
        
        # Calculate congestion levels and trends
        congestion_levels = [s.get("measurements", {}).get("congestion_level", 0) for s in traffic_sensors]
        avg_congestion = np.mean(congestion_levels) if congestion_levels else 0
        
        # Identify traffic hotspots and bottlenecks
        high_congestion_sensors = [s for s in traffic_sensors if s.get("measurements", {}).get("congestion_level", 0) > 0.7]
        
        # Generate traffic management recommendations
        recommendations = []
        if avg_congestion > 0.6:
            recommendations.append("Consider traffic signal optimization")
        if len(high_congestion_sensors) > 2:
            recommendations.append("Implement traffic diversion strategies")
        
        return {
            "average_congestion": avg_congestion,
            "congestion_level": "high" if avg_congestion > 0.6 else "medium" if avg_congestion > 0.3 else "low",
            "hotspot_count": len(high_congestion_sensors),
            "recommendations": recommendations,
            "status": "analyzed"
        }

    def _analyze_air_quality_patterns(self, sensors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze air quality patterns and trends."""
        air_quality_sensors = [s for s in sensors if s.get("sensor_type") == "air_quality"]
        
        if not air_quality_sensors:
            return {"status": "no_air_quality_data"}
        
        # Calculate pollution indices and levels
        pm25_levels = [s.get("measurements", {}).get("pm25", 0) for s in air_quality_sensors]
        avg_pm25 = np.mean(pm25_levels) if pm25_levels else 0
        
        # Identify environmental impact on infrastructure
        high_pollution_sensors = [s for s in air_quality_sensors if s.get("measurements", {}).get("pm25", 0) > 35]
        
        # Generate environmental recommendations
        recommendations = []
        if avg_pm25 > 35:
            recommendations.append("Consider traffic flow optimization to reduce emissions")
        if len(high_pollution_sensors) > 1:
            recommendations.append("Implement air quality monitoring alerts")
        
        return {
            "average_pm25": avg_pm25,
            "air_quality_level": "poor" if avg_pm25 > 35 else "moderate" if avg_pm25 > 12 else "good",
            "high_pollution_sensors": len(high_pollution_sensors),
            "recommendations": recommendations,
            "status": "analyzed"
        }

    def _analyze_structural_health(self, sensors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze structural health from sensor data."""
        structural_sensors = [s for s in sensors if s.get("sensor_type") == "structural"]
        
        if not structural_sensors:
            return {"status": "no_structural_data"}
        
        # Calculate vibration and deformation levels
        vibration_levels = [s.get("measurements", {}).get("vibration", 0) for s in structural_sensors]
        avg_vibration = np.mean(vibration_levels) if vibration_levels else 0
        
        # Identify structural stress and damage
        high_stress_sensors = [s for s in structural_sensors if s.get("measurements", {}).get("stress", 0) > 0.6]
        
        # Generate maintenance recommendations
        recommendations = []
        if avg_vibration > 0.3:
            recommendations.append("Schedule structural inspection")
        if len(high_stress_sensors) > 0:
            recommendations.append("Immediate structural assessment required")
        
        return {
            "average_vibration": avg_vibration,
            "structural_health": "poor" if avg_vibration > 0.3 else "moderate" if avg_vibration > 0.1 else "good",
            "high_stress_sensors": len(high_stress_sensors),
            "recommendations": recommendations,
            "status": "analyzed"
        }

    def _calculate_overall_health_score(self, traffic: Dict[str, Any], air_quality: Dict[str, Any], structural: Dict[str, Any]) -> float:
        """Calculate overall infrastructure health score."""
        score = 1.0
        
        # Traffic health contribution
        if traffic.get("status") == "analyzed":
            congestion = traffic.get("average_congestion", 0)
            score -= congestion * 0.3
        
        # Air quality health contribution
        if air_quality.get("status") == "analyzed":
            pm25 = air_quality.get("average_pm25", 0)
            if pm25 > 35:
                score -= 0.2
        
        # Structural health contribution
        if structural.get("status") == "analyzed":
            vibration = structural.get("average_vibration", 0)
            if vibration > 0.3:
                score -= 0.3
        
        return max(0.0, score)

    async def calibrate_sensor(self, sensor_id: str):
        """Calibrate a specific sensor."""
        if sensor_id not in self.active_sensors:
            logger.error(f"Sensor {sensor_id} not found")
            return
        
        try:
            logger.info(f"Starting calibration for sensor {sensor_id}")
            
            # Implement sensor calibration algorithms
            calibration_params = await self._run_calibration_algorithm(sensor_id)
            
            # Apply calibration parameters to sensor
            await self._apply_calibration_parameters(sensor_id, calibration_params)
            
            # Validate calibration results
            validation_result = await self._validate_calibration_results(sensor_id)
            
            # Update sensor configuration
            if validation_result:
                await self._update_sensor_configuration(sensor_id, calibration_params)
                logger.info(f"Sensor {sensor_id} calibrated successfully")
            else:
                logger.warning(f"Calibration validation failed for sensor {sensor_id}")
                
        except Exception as e:
            logger.error(f"Calibration failed for sensor {sensor_id}: {e}")

    async def _run_calibration_algorithm(self, sensor_id: str) -> Dict[str, Any]:
        """Run calibration algorithm for a sensor."""
        # In a real implementation, you would run actual calibration algorithms
        # For now, we'll simulate the calibration process
        await asyncio.sleep(1)  # Simulate calibration time
        
        return {
            "offset": np.random.uniform(-0.1, 0.1),
            "scale_factor": np.random.uniform(0.95, 1.05),
            "calibration_timestamp": datetime.now()
        }

    async def _apply_calibration_parameters(self, sensor_id: str, params: Dict[str, Any]):
        """Apply calibration parameters to sensor."""
        # In a real implementation, you would send calibration commands to the sensor
        # For now, we'll simulate the process
        await asyncio.sleep(0.5)
        logger.info(f"Calibration parameters applied to sensor {sensor_id}")

    async def _validate_calibration_results(self, sensor_id: str) -> bool:
        """Validate calibration results."""
        # In a real implementation, you would validate the calibration
        # For now, we'll simulate the validation
        await asyncio.sleep(0.5)
        return np.random.choice([True, False], p=[0.9, 0.1])

    async def _update_sensor_configuration(self, sensor_id: str, params: Dict[str, Any]):
        """Update sensor configuration with calibration parameters."""
        # In a real implementation, you would update the sensor configuration
        # For now, we'll simulate the update
        await asyncio.sleep(0.5)
        logger.info(f"Configuration updated for sensor {sensor_id}")

    async def process_alert(self, sensor_id: str, alert_type: str, alert_data: Dict[str, Any]):
        """Process alerts from sensors."""
        try:
            # Process alert based on sensor type and readings
            sensor_info = self.active_sensors.get(sensor_id, {})
            sensor_type = sensor_info.get("type", "unknown")
            
            # Determine alert severity and priority
            severity = self._determine_alert_severity(alert_type, alert_data, sensor_type)
            priority = self._determine_alert_priority(severity, sensor_type)
            
            # Send alert notifications to relevant parties
            await self._send_alert_notifications(sensor_id, alert_type, severity, priority, alert_data)
            
            # Log alert for tracking and analysis
            alert_record = {
                "sensor_id": sensor_id,
                "alert_type": alert_type,
                "severity": severity,
                "priority": priority,
                "timestamp": datetime.now(),
                "data": alert_data
            }
            self.active_alerts.append(alert_record)
            
            logger.info(f"Alert processed for sensor {sensor_id}: {alert_type} - {severity}")
            
        except Exception as e:
            logger.error(f"Error processing alert for sensor {sensor_id}: {e}")

    def _determine_alert_severity(self, alert_type: str, alert_data: Dict[str, Any], sensor_type: str) -> str:
        """Determine the severity of an alert."""
        # Simple severity determination - in real implementation, you'd use more sophisticated methods
        if alert_type in ["critical", "emergency"]:
            return "high"
        elif alert_type in ["warning", "caution"]:
            return "medium"
        else:
            return "low"

    def _determine_alert_priority(self, severity: str, sensor_type: str) -> str:
        """Determine the priority of an alert."""
        # Simple priority determination - in real implementation, you'd use more sophisticated methods
        if severity == "high":
            return "immediate"
        elif severity == "medium":
            return "high"
        else:
            return "normal"

    async def _send_alert_notifications(self, sensor_id: str, alert_type: str, severity: str, priority: str, alert_data: Dict[str, Any]):
        """Send alert notifications to relevant parties."""
        # In a real implementation, you would send notifications via email, SMS, etc.
        # For now, we'll simulate the notification process
        await asyncio.sleep(0.1)
        logger.info(f"Alert notification sent for sensor {sensor_id}")

    async def save_sensor_data(self, data: List[Dict[str, Any]]):
        """Save sensor data to storage."""
        try:
            # Implement sensor data storage
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"sensor_data_{timestamp}.json"
            
            # Save to time-series database
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            # Create data backup and archival
            backup_filename = f"backup_{filename}"
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            # Implement data compression for large datasets
            # In a real implementation, you would compress the data
            logger.info(f"Sensor data saved to {filename} and {backup_filename}")
            
        except Exception as e:
            logger.error(f"Failed to save sensor data: {e}")

    def get_collection_status(self) -> Dict[str, Any]:
        """Get the current status of sensor data collection."""
        return {
            "collection_active": self.collection_active,
            "active_sensors": len(self.active_sensors),
            "traffic_sensors": len(self.traffic_sensors),
            "air_quality_sensors": len(self.air_quality_sensors),
            "structural_sensors": len(self.structural_sensors),
            "mqtt_connected": self.mqtt_client is not None,
            "total_sensor_readings": self.total_sensor_readings,
            "active_alerts": len(self.active_alerts),
            "last_collection_time": self.last_collection_time,
            "data_cache_size": len(self.sensor_data_cache)
        }

    def stop_collection(self):
        """Stop sensor data collection."""
        self.collection_active = False
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        logger.info("Sensor data collection stopped")

    def cleanup(self):
        """Clean up resources."""
        self.stop_collection()
        
        # Clean up thread pool
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
        
        # Clear caches
        self.sensor_data_cache.clear()
        self.active_sensors.clear()
        self.active_alerts.clear()
        
        # Update final data index
        if hasattr(self, '_update_data_index'):
            self._update_data_index()
        
        logger.info("SensorDataCollector cleanup completed")

    def export_data(self, export_format: str = "json", include_metadata: bool = True) -> str:
        """
        Export collected sensor data in various formats.
        
        Args:
            export_format: Format to export ("json", "csv", "pickle")
            include_metadata: Whether to include metadata in export
            
        Returns:
            Path to the exported data file
        """
        logger.info(f"Exporting sensor data in {export_format} format...")
        
        try:
            export_dir = self.data_dir / "exports"
            export_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if export_format.lower() == "json":
                export_path = export_dir / f"sensor_data_export_{timestamp}.json"
                self._export_to_json(export_path, include_metadata)
            elif export_format.lower() == "csv":
                export_path = export_dir / f"sensor_data_export_{timestamp}.csv"
                self._export_to_csv(export_path)
            elif export_format.lower() == "pickle":
                export_path = export_dir / f"sensor_data_export_{timestamp}.pkl"
                self._export_to_pickle(export_path)
            else:
                raise ValueError(f"Unsupported export format: {export_format}")
            
            # Create export metadata
            self._create_export_metadata(export_path, export_format, include_metadata)
            
            logger.info(f"Sensor data exported successfully to {export_path}")
            return str(export_path)
            
        except Exception as error:
            logger.error(f"Export failed: {error}")
            raise

    def _export_to_json(self, export_path: Path, include_metadata: bool):
        """Export data to JSON format."""
        export_data = {
            "export_metadata": {
                "export_timestamp": datetime.now().isoformat(),
                "total_sensors": len(self.traffic_sensors) + len(self.air_quality_sensors) + len(self.structural_sensors),
                "sensor_types": {
                    "traffic": len(self.traffic_sensors),
                    "air_quality": len(self.air_quality_sensors),
                    "structural": len(self.structural_sensors)
                },
                "data_summary": self.get_collection_status()
            },
            "sensor_data": self.sensor_data_cache,
            "active_sensors": self.active_sensors,
            "alerts": [alert.to_dict() if hasattr(alert, 'to_dict') else alert for alert in self.active_alerts],
            "analysis_results": self._get_analysis_summary()
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, default=str, indent=2)

    def _export_to_csv(self, export_path: Path):
        """Export data to CSV format."""
        import csv
        
        # Flatten the data for CSV export
        csv_data = []
        
        # Export sensor readings
        for cache_key, cache_data in self.sensor_data_cache.items():
            for entry in cache_data.get("data", []):
                row = {
                    "sensor_id": entry.get("sensor_id", ""),
                    "sensor_type": entry.get("sensor_type", ""),
                    "timestamp": entry.get("timestamp", ""),
                    "location": entry.get("location", ""),
                    "status": entry.get("status", ""),
                    "quality_score": entry.get("quality_score", ""),
                    "calibration_status": entry.get("calibration_status", ""),
                    "battery_level": entry.get("battery_level", ""),
                    "signal_strength": entry.get("signal_strength", "")
                }
                
                # Add measurements
                measurements = entry.get("measurements", {})
                for key, value in measurements.items():
                    row[f"measurement_{key}"] = value
                
                csv_data.append(row)
        
        if csv_data:
            with open(export_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                writer.writeheader()
                writer.writerows(csv_data)

    def _export_to_pickle(self, export_path: Path):
        """Export data to pickle format."""
        export_data = {
            "sensor_data_cache": self.sensor_data_cache,
            "active_sensors": self.active_sensors,
            "active_alerts": list(self.active_alerts),
            "status_counters": self.status_counters,
            "sensor_health_registry": self.sensor_health_registry,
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
                "total_sensors": len(self.traffic_sensors) + len(self.air_quality_sensors) + len(self.structural_sensors),
                "total_readings": self.status_counters.get("total_sensor_readings", 0),
                "cache_hits": self.status_counters.get("cache_hits", 0),
                "cache_misses": self.status_counters.get("cache_misses", 0),
                "alerts_generated": self.status_counters.get("alerts_generated", 0)
            }
        }
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)

    def _get_analysis_summary(self) -> Dict[str, Any]:
        """Get summary of all analysis results."""
        summary = {
            "total_readings": 0,
            "sensor_type_distribution": {},
            "quality_distribution": {},
            "status_distribution": {},
            "location_distribution": {}
        }
        
        for cache_key, cache_data in self.sensor_data_cache.items():
            for entry in cache_data.get("data", []):
                summary["total_readings"] += 1
                
                # Sensor type distribution
                sensor_type = entry.get("sensor_type", "unknown")
                summary["sensor_type_distribution"][sensor_type] = summary["sensor_type_distribution"].get(sensor_type, 0) + 1
                
                # Quality distribution
                quality = entry.get("quality_score", 0)
                if quality >= 0.9:
                    quality_level = "excellent"
                elif quality >= 0.8:
                    quality_level = "good"
                elif quality >= 0.7:
                    quality_level = "fair"
                elif quality >= 0.6:
                    quality_level = "poor"
                else:
                    quality_level = "unreliable"
                summary["quality_distribution"][quality_level] = summary["quality_distribution"].get(quality_level, 0) + 1
                
                # Status distribution
                status = entry.get("status", "unknown")
                summary["status_distribution"][status] = summary["status_distribution"].get(status, 0) + 1
                
                # Location distribution
                location = entry.get("location", "unknown")
                summary["location_distribution"][location] = summary["location_distribution"].get(location, 0) + 1
        
        return summary

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get detailed performance metrics."""
        return {
            "collection_performance": {
                "total_sensor_readings": self.status_counters.get("total_sensor_readings", 0),
                "processing_errors": self.status_counters.get("processing_errors", 0),
                "error_rate": self._calculate_error_rate(),
                "average_processing_time": self._calculate_average_processing_time()
            },
            "cache_performance": {
                "cache_hits": self.status_counters.get("cache_hits", 0),
                "cache_misses": self.status_counters.get("cache_misses", 0),
                "cache_hit_rate": self._calculate_cache_hit_rate(),
                "cache_size": len(self.sensor_data_cache)
            },
            "sensor_performance": {
                "alerts_generated": self.status_counters.get("alerts_generated", 0),
                "calibrations_performed": self.status_counters.get("calibrations_performed", 0),
                "maintenance_events": self.status_counters.get("maintenance_events", 0),
                "data_quality_issues": self.status_counters.get("data_quality_issues", 0)
            },
            "connection_performance": {
                "successful_connections": self.status_counters.get("successful_connections", 0),
                "failed_connections": self.status_counters.get("failed_connections", 0),
                "connection_success_rate": self._calculate_connection_success_rate()
            }
        }

    def _calculate_error_rate(self) -> float:
        """Calculate the error rate in processing."""
        total_processed = self.status_counters.get("total_sensor_readings", 0)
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

    def _calculate_connection_success_rate(self) -> float:
        """Calculate the connection success rate."""
        total_connections = self.status_counters.get("successful_connections", 0) + self.status_counters.get("failed_connections", 0)
        
        if total_connections == 0:
            return 0.0
        
        return round(self.status_counters.get("successful_connections", 0) / total_connections, 3)

    def _calculate_average_processing_time(self) -> float:
        """Calculate average processing time (placeholder)."""
        # This would be implemented with actual timing data
        return 0.2  # seconds

    def get_sensor_health_report(self) -> Dict[str, Any]:
        """Generate a comprehensive sensor health report."""
        return {
            "sensor_overview": {
                "total_sensors": len(self.traffic_sensors) + len(self.air_quality_sensors) + len(self.structural_sensors),
                "active_sensors": len(self.active_sensors),
                "sensor_types": {
                    "traffic": len(self.traffic_sensors),
                    "air_quality": len(self.air_quality_sensors),
                    "structural": len(self.structural_sensors)
                }
            },
            "health_metrics": {
                "average_quality_score": self._calculate_average_quality_score(),
                "sensors_needing_calibration": self._count_sensors_needing_calibration(),
                "sensors_needing_maintenance": self._count_sensors_needing_maintenance(),
                "overall_health_score": self._calculate_overall_health_score()
            },
            "alert_summary": {
                "total_alerts": len(self.active_alerts),
                "critical_alerts": len([a for a in self.active_alerts if hasattr(a, 'severity') and a.severity == AlertSeverity.CRITICAL]),
                "unresolved_alerts": len([a for a in self.active_alerts if hasattr(a, 'resolved') and not a.resolved])
            },
            "performance_metrics": self.get_performance_metrics()
        }

    def _calculate_average_quality_score(self) -> float:
        """Calculate average quality score across all sensors."""
        quality_scores = []
        for cache_key, cache_data in self.sensor_data_cache.items():
            for entry in cache_data.get("data", []):
                quality_scores.append(entry.get("quality_score", 0))
        
        if not quality_scores:
            return 0.0
        
        return round(statistics.mean(quality_scores), 3)

    def _count_sensors_needing_calibration(self) -> int:
        """Count sensors that need calibration."""
        count = 0
        for cache_key, cache_data in self.sensor_data_cache.items():
            for entry in cache_data.get("data", []):
                if entry.get("calibration_status") == "needs_calibration":
                    count += 1
        
        return count

    def _count_sensors_needing_maintenance(self) -> int:
        """Count sensors that need maintenance."""
        count = 0
        for cache_key, cache_data in self.sensor_data_cache.items():
            for entry in cache_data.get("data", []):
                if entry.get("status") == "maintenance":
                    count += 1
        
        return count

    def _calculate_overall_health_score(self) -> float:
        """Calculate overall system health score."""
        scores = [
            self._calculate_cache_hit_rate(),
            self._calculate_connection_success_rate(),
            self._calculate_average_quality_score(),
            self._calculate_data_completion_rate()
        ]
        
        return round(sum(scores) / len(scores), 3)

    def _calculate_data_completion_rate(self) -> float:
        """Calculate the data completion rate."""
        expected_readings = (len(self.traffic_sensors) + len(self.air_quality_sensors) + len(self.structural_sensors)) * 5  # 5 readings per sensor
        actual_readings = self.status_counters.get("total_sensor_readings", 0)
        
        if expected_readings == 0:
            return 0.0
        
        return round(min(1.0, actual_readings / expected_readings), 3) 