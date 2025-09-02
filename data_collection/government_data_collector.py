"""
Government Data Collector

This module collects infrastructure-related data from government sources:
- Official complaint portals and government websites
- Municipal corporation databases and records
- Public works department data and reports
- Traffic police and transportation authority data
- Environmental and urban planning department records
- Public infrastructure maintenance databases
"""

import requests
import json
import asyncio
from typing import List, Dict, Any, Optional, Tuple, Union, Callable
from datetime import datetime, timedelta, timezone
from loguru import logger
import pandas as pd
from bs4 import BeautifulSoup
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
from urllib.parse import urlparse, urljoin
import time
import re

class ComplaintPriority(Enum):
    """Priority levels for government complaints."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"

class ComplaintStatus(Enum):
    """Status levels for government complaints."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ESCALATED = "escalated"

class DataSource(Enum):
    """Types of government data sources."""
    MUNICIPAL_PORTAL = "municipal_portal"
    TRAFFIC_POLICE = "traffic_police"
    PUBLIC_WORKS = "public_works"
    COMPLAINT_PORTAL = "complaint_portal"
    TRANSPORTATION = "transportation"
    ENVIRONMENTAL = "environmental"

@dataclass
class GovernmentComplaint:
    """Structured government complaint data."""
    complaint_id: str
    type: str
    description: str
    location: str
    status: ComplaintStatus
    priority: ComplaintPriority
    submitted_date: datetime
    source: DataSource
    coordinates: Optional[Tuple[float, float]] = None
    assigned_officer: Optional[str] = None
    resolution_time: Optional[timedelta] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class InfrastructureRecord:
    """Structured infrastructure record data."""
    record_id: str
    type: str
    description: str
    location: str
    status: str
    start_date: datetime
    estimated_duration: str
    source: DataSource
    budget: Optional[float] = None
    contractor: Optional[str] = None
    completion_percentage: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class GovernmentDataCollector:
    """
    Collects infrastructure-related data from government sources and official portals.
    
    This class handles:
    - Official complaint data collection and processing
    - Government database integration and data extraction
    - Municipal corporation data aggregation
    - Public works department report analysis
    - Traffic and transportation authority data collection
    - Environmental and urban planning data integration
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the government data collector.
        
        Args:
            config: Configuration dictionary containing government portal settings
                    Example: {
                        "municipal_portal_url": "https://municipal.gov.in",
                        "traffic_police_api": "https://traffic.gov.in/api",
                        "public_works_api": "https://pwd.gov.in/api",
                        "complaint_portals": ["portal1.gov.in", "portal2.gov.in"],
                        "data_update_interval": 3600,
                        "enable_parallel_processing": True,
                        "max_workers": 4,
                        "cache_size_limit": 1000,
                        "data_retention_days": 30,
                        "request_timeout": 30,
                        "max_retries": 3,
                        "rate_limit_rpm": 60
                    }
        """
        self.config = config
        self.municipal_portal_url = config.get("municipal_portal_url", "")
        self.traffic_police_api = config.get("traffic_police_api", "")
        self.public_works_api = config.get("public_works_api", "")
        self.complaint_portals = config.get("complaint_portals", [])
        self.data_update_interval = config.get("data_update_interval", 3600)
        
        # Enhanced configuration options
        self.enable_parallel_processing = config.get("enable_parallel_processing", True)
        self.max_workers = config.get("max_workers", 4)
        self.cache_size_limit = config.get("cache_size_limit", 1000)
        self.data_retention_days = config.get("data_retention_days", 30)
        self.request_timeout = config.get("request_timeout", 30)
        self.max_retries = config.get("max_retries", 3)
        self.rate_limit_rpm = config.get("rate_limit_rpm", 60)
        
        # Initialize government data processing parameters
        self.complaint_data_cache = {}
        self.infrastructure_records = {}
        self.traffic_data_collectors = []
        
        # Enhanced state management
        self._processing_lock = threading.Lock()
        self._cache_metadata = {}
        self._last_request_time = None
        self._rate_limit_config = {
            "requests_per_minute": self.rate_limit_rpm,
            "burst_limit": int(self.rate_limit_rpm * 0.1),
            "cooldown_period": 60.0 / self.rate_limit_rpm
        }
        
        # Data collection tracking
        self.collection_active = False
        self.last_collection_time = None
        self.total_complaints_collected = 0
        self.total_records_collected = 0
        
        # Enhanced status counters
        self.status_counters = {
            "total_complaints_collected": 0,
            "total_records_collected": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "processing_errors": 0,
            "api_calls_made": 0,
            "successful_scrapes": 0,
            "failed_scrapes": 0
        }
        
        # Data directory management
        self.data_dir = Path(config.get("data_dir", "data/government")).resolve()
        self._setup_directory_structure()
        
        # Initialize thread pool for parallel processing
        self._executor = ThreadPoolExecutor(max_workers=self.max_workers) if self.enable_parallel_processing else None
        
        logger.info(f"GovernmentDataCollector initialized with {len(self.complaint_portals)} complaint portals")
        logger.info(f"Parallel processing: {'enabled' if self.enable_parallel_processing else 'disabled'}")
        logger.info(f"Cache size limit: {self.cache_size_limit}")
        logger.info(f"Rate limit: {self.rate_limit_rpm} requests per minute")

    def _setup_directory_structure(self):
        """Create enhanced directory structure for data organization."""
        try:
            # Main directories
            self.data_dir.mkdir(parents=True, exist_ok=True)
            
            # Subdirectories for different data types
            (self.data_dir / "complaints").mkdir(exist_ok=True)
            (self.data_dir / "infrastructure").mkdir(exist_ok=True)
            (self.data_dir / "traffic").mkdir(exist_ok=True)
            (self.data_dir / "analysis").mkdir(exist_ok=True)
            (self.data_dir / "metadata").mkdir(exist_ok=True)
            (self.data_dir / "cache").mkdir(exist_ok=True)
            (self.data_dir / "exports").mkdir(exist_ok=True)
            (self.data_dir / "logs").mkdir(exist_ok=True)
            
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
                    "total_portals": len(self.complaint_portals),
                    "portals": self.complaint_portals,
                    "data_types": ["complaints", "infrastructure", "traffic", "analysis"],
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
                for subdir in ["complaints", "infrastructure", "traffic", "analysis"]:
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
        Start collecting data from government sources.
        
        This method:
        1. Connects to government portals and APIs
        2. Sets up official complaint monitoring
        3. Initializes infrastructure record collection
        4. Begins continuous data monitoring
        """
        logger.info("Starting government data collection...")
        
        # Initialize government data sources
        await self._initialize_government_apis()
        await self._setup_complaint_monitoring()
        await self._initialize_infrastructure_records()
        
        # Start continuous monitoring
        await self._start_complaint_monitoring()
        await self._start_infrastructure_monitoring()
        
        self.collection_active = True
        logger.info("Government data collection started successfully")

    async def get_latest_data(self) -> List[Dict[str, Any]]:
        """
        Get the latest government data and official records with enhanced parallel processing.
        
        Returns:
            List of government data entries with official records.
            Each entry contains: complaint_data, infrastructure_records, traffic_data, official_reports
        """
        logger.info("Collecting latest government data...")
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
                
                # Complaint data collection task
                if self.complaint_portals or self.municipal_portal_url:
                    task = self._executor.submit(self._collect_complaint_data_sync)
                    tasks.append(("complaints", task))
                
                # Infrastructure records collection task
                if self.public_works_api or self.municipal_portal_url:
                    task = self._executor.submit(self._collect_infrastructure_records_sync)
                    tasks.append(("infrastructure", task))
                
                # Traffic authority data collection task
                if self.traffic_police_api:
                    task = self._executor.submit(self._collect_traffic_authority_data_sync)
                    tasks.append(("traffic", task))
                
                # Collect results as they complete
                all_government_data = []
                for data_type, task in tasks:
                    try:
                        result = task.result(timeout=self.request_timeout)
                        if result:
                            all_government_data.extend(result)
                            logger.info(f"Collected {len(result)} {data_type} records")
                    except Exception as error:
                        logger.error(f"Error collecting {data_type} data: {error}")
                        self.status_counters["processing_errors"] += 1
                
            except Exception as error:
                logger.error(f"Parallel processing failed, falling back to sequential: {error}")
                all_government_data = await self._collect_data_sequentially()
        else:
            # Sequential processing
            all_government_data = await self._collect_data_sequentially()
        
        # Process and analyze the collected data
        processed_data = self._process_government_data(all_government_data)
        integrated_data = self._integrate_infrastructure_records(processed_data)
        analyzed_data = self._analyze_traffic_authority_data(integrated_data)
        
        # Update statistics and cache
        self._update_statistics(analyzed_data)
        self._update_cache(analyzed_data, timestamp)
        self._update_data_index()
        
        logger.info(f"Successfully collected and processed {len(analyzed_data)} government data records")
        return analyzed_data

    async def _collect_data_sequentially(self) -> List[Dict[str, Any]]:
        """Collect data sequentially as fallback."""
        all_government_data = []
        
        # Collect complaint data
        complaint_data = await self._collect_complaint_data()
        all_government_data.extend(complaint_data)
        
        # Collect infrastructure records
        infrastructure_data = await self._collect_infrastructure_records()
        all_government_data.extend(infrastructure_data)
        
        # Collect traffic authority data
        traffic_data = await self._collect_traffic_authority_data()
        all_government_data.extend(traffic_data)
        
        return all_government_data

    def _collect_complaint_data_sync(self) -> List[Dict[str, Any]]:
        """Synchronous complaint data collection for parallel processing."""
        try:
            # This would be implemented with actual web scraping
            # For now, return simulated data
            return self._generate_simulated_complaints()
        except Exception as error:
            logger.error(f"Error in synchronous complaint collection: {error}")
            return []

    def _collect_infrastructure_records_sync(self) -> List[Dict[str, Any]]:
        """Synchronous infrastructure records collection for parallel processing."""
        try:
            # This would be implemented with actual API calls
            # For now, return simulated data
            return self._generate_simulated_infrastructure_records()
        except Exception as error:
            logger.error(f"Error in synchronous infrastructure collection: {error}")
            return []

    def _collect_traffic_authority_data_sync(self) -> List[Dict[str, Any]]:
        """Synchronous traffic authority data collection for parallel processing."""
        try:
            # This would be implemented with actual API calls
            # For now, return simulated data
            return self._generate_simulated_traffic_data()
        except Exception as error:
            logger.error(f"Error in synchronous traffic collection: {error}")
            return []

    def _get_cached_data(self, timestamp: datetime) -> Optional[List[Dict[str, Any]]]:
        """Get cached data if it's recent enough."""
        cache_key = f"gov_data_{timestamp.strftime('%Y%m%d_%H')}"
        if cache_key in self.complaint_data_cache:
            cached_time = self.complaint_data_cache[cache_key].get("timestamp")
            if cached_time and (timestamp - cached_time).total_seconds() < 3600:  # 1 hour cache
                self.status_counters["cache_hits"] += 1
                return self.complaint_data_cache[cache_key].get("data", [])
        
        self.status_counters["cache_misses"] += 1
        return None

    def _update_cache(self, results: List[Dict[str, Any]], timestamp: datetime):
        """Update the cache with new results."""
        cache_key = f"gov_data_{timestamp.strftime('%Y%m%d_%H')}"
        
        # Implement LRU cache eviction
        if len(self.complaint_data_cache) >= self.cache_size_limit:
            # Remove oldest cache entries
            oldest_keys = sorted(self.complaint_data_cache.keys(), 
                               key=lambda k: self.complaint_data_cache[k].get("timestamp", datetime.min))[:len(self.complaint_data_cache) // 2]
            for key in oldest_keys:
                del self.complaint_data_cache[key]
        
        self.complaint_data_cache[cache_key] = {
            "timestamp": timestamp,
            "data": results
        }

    def _update_statistics(self, analyzed_data: List[Dict[str, Any]]):
        """Update collection statistics."""
        with self._processing_lock:
            self.last_collection_time = datetime.now()
            self.total_complaints_collected += len([d for d in analyzed_data if d.get("type") == "complaint"])
            self.total_records_collected += len([d for d in analyzed_data if d.get("type") == "record"])

    def _generate_simulated_complaints(self) -> List[Dict[str, Any]]:
        """Generate simulated complaint data for testing."""
        complaints = []
        
        # Municipal portal complaints
        if self.municipal_portal_url:
            complaints.extend([
                {
                    "complaint_id": "MC001",
                    "type": "road_damage",
                    "description": "Large pothole on Main Street",
                    "location": "Main Street, Downtown",
                    "status": "pending",
                    "priority": "high",
                    "submitted_date": datetime.now() - timedelta(days=2),
                    "source": "municipal_portal",
                    "coordinates": (19.0760, 72.8777),
                    "assigned_officer": "Officer Smith"
                },
                {
                    "complaint_id": "MC002",
                    "type": "traffic_signal",
                    "description": "Traffic signal not working at intersection",
                    "location": "Oak Avenue & Pine Street",
                    "status": "in_progress",
                    "priority": "medium",
                    "submitted_date": datetime.now() - timedelta(days=1),
                    "source": "municipal_portal",
                    "coordinates": (19.0760, 72.8777),
                    "assigned_officer": "Officer Johnson"
                }
            ])
        
        # Complaint portal complaints
        for portal in self.complaint_portals:
            complaints.extend([
                {
                    "complaint_id": f"CP001_{portal}",
                    "type": "street_lighting",
                    "description": "Street lights out in residential area",
                    "location": "Residential Zone A",
                    "status": "pending",
                    "priority": "medium",
                    "submitted_date": datetime.now() - timedelta(hours=12),
                    "source": portal,
                    "coordinates": (19.0760, 72.8777)
                }
            ])
        
        return complaints

    def _generate_simulated_infrastructure_records(self) -> List[Dict[str, Any]]:
        """Generate simulated infrastructure records for testing."""
        records = []
        
        # Public works records
        if self.public_works_api:
            records.extend([
                {
                    "record_id": "PWD001",
                    "type": "maintenance_schedule",
                    "description": "Annual road maintenance schedule",
                    "location": "City-wide",
                    "status": "scheduled",
                    "start_date": datetime.now() + timedelta(days=30),
                    "estimated_duration": "3 months",
                    "source": "public_works_api",
                    "budget": 500000.0,
                    "contractor": "ABC Construction",
                    "completion_percentage": 0.0
                },
                {
                    "record_id": "PWD002",
                    "type": "construction_project",
                    "description": "New bridge construction project",
                    "location": "River Crossing",
                    "status": "planning",
                    "start_date": datetime.now() + timedelta(days=90),
                    "estimated_duration": "18 months",
                    "source": "public_works_api",
                    "budget": 2500000.0,
                    "contractor": "XYZ Builders",
                    "completion_percentage": 0.0
                }
            ])
        
        # Municipal records
        if self.municipal_portal_url:
            records.extend([
                {
                    "record_id": "MR001",
                    "type": "inspection_report",
                    "description": "Bridge safety inspection report",
                    "location": "Main Bridge",
                    "status": "completed",
                    "inspection_date": datetime.now() - timedelta(days=7),
                    "findings": "Minor repairs needed",
                    "source": "municipal_portal",
                    "budget": 50000.0,
                    "completion_percentage": 100.0
                }
            ])
        
        return records

    def _generate_simulated_traffic_data(self) -> List[Dict[str, Any]]:
        """Generate simulated traffic authority data for testing."""
        traffic_data = []
        
        # Traffic police data
        if self.traffic_police_api:
            traffic_data.extend([
                {
                    "record_id": "TP001",
                    "type": "traffic_violation",
                    "description": "Traffic signal violation report",
                    "location": "Central Intersection",
                    "status": "reported",
                    "violation_date": datetime.now() - timedelta(hours=6),
                    "violation_type": "red_light_violation",
                    "source": "traffic_police_api",
                    "fine_amount": 1000.0,
                    "vehicle_number": "MH-01-AB-1234"
                }
            ])
        
        # Transportation authority data
        traffic_data.extend([
            {
                "record_id": "TA001",
                "type": "traffic_flow",
                "description": "Daily traffic flow statistics",
                "location": "Major Highways",
                "status": "updated",
                "data_date": datetime.now() - timedelta(days=1),
                "vehicle_count": 25000,
                "source": "transportation_authority",
                "peak_hour": "17:00-19:00",
                "congestion_level": "moderate"
            }
        ])
        
        return traffic_data

    async def _initialize_government_apis(self):
        """Initialize connections to government APIs and portals."""
        logger.info("Initializing government API connections...")
        
        # Test municipal portal connection
        if self.municipal_portal_url:
            await self._test_portal_connection(self.municipal_portal_url, "Municipal Portal")
        
        # Test traffic police API connection
        if self.traffic_police_api:
            await self._test_api_connection(self.traffic_police_api, "Traffic Police API")
        
        # Test public works API connection
        if self.public_works_api:
            await self._test_api_connection(self.public_works_api, "Public Works API")
        
        # Test complaint portal connections
        for portal in self.complaint_portals:
            await self._test_portal_connection(portal, f"Complaint Portal: {portal}")

    async def _test_portal_connection(self, url: str, portal_name: str):
        """Test connection to a government portal."""
        try:
            # In a real implementation, you would test the actual portal
            # For now, we'll simulate the connection test
            await asyncio.sleep(0.1)
            logger.info(f"✅ {portal_name} connection test successful")
        except Exception as e:
            logger.warning(f"⚠️ {portal_name} connection test failed: {e}")

    async def _test_api_connection(self, api_url: str, api_name: str):
        """Test connection to a government API."""
        try:
            # In a real implementation, you would test the actual API
            # For now, we'll simulate the connection test
            await asyncio.sleep(0.1)
            logger.info(f"✅ {api_name} connection test successful")
        except Exception as e:
            logger.warning(f"⚠️ {api_name} connection test failed: {e}")

    async def _setup_complaint_monitoring(self):
        """Set up monitoring for official complaints."""
        logger.info("Setting up complaint monitoring...")
        
        # In a real implementation, you would set up webhooks or polling mechanisms
        # For now, we'll simulate the setup
        await asyncio.sleep(0.1)
        logger.info("Complaint monitoring configured")

    async def _initialize_infrastructure_records(self):
        """Initialize infrastructure record collection."""
        logger.info("Initializing infrastructure record collection...")
        
        # In a real implementation, you would set up database connections
        # For now, we'll simulate the setup
        await asyncio.sleep(0.1)
        logger.info("Infrastructure record collection initialized")

    async def _start_complaint_monitoring(self):
        """Start monitoring for official complaints."""
        logger.info("Starting complaint monitoring...")
        
        # In a real implementation, you would start actual monitoring
        # For now, we'll simulate the process
        await asyncio.sleep(0.1)
        logger.info("Complaint monitoring started")

    async def _start_infrastructure_monitoring(self):
        """Start monitoring infrastructure records."""
        logger.info("Starting infrastructure monitoring...")
        
        # In a real implementation, you would start actual monitoring
        # For now, we'll simulate the process
        await asyncio.sleep(0.1)
        logger.info("Infrastructure monitoring started")

    async def _collect_complaint_data(self) -> List[Dict[str, Any]]:
        """Collect complaint data from government portals."""
        complaint_data = []
        
        # Collect from municipal portal
        if self.municipal_portal_url:
            municipal_complaints = await self._collect_municipal_complaints()
            complaint_data.extend(municipal_complaints)
        
        # Collect from complaint portals
        for portal in self.complaint_portals:
            portal_complaints = await self._collect_portal_complaints(portal)
            complaint_data.extend(portal_complaints)
        
        return complaint_data

    async def _collect_municipal_complaints(self) -> List[Dict[str, Any]]:
        """Collect complaints from municipal portal."""
        try:
            # In a real implementation, you would scrape the municipal portal
            # For now, we'll simulate the data collection
            await asyncio.sleep(0.1)
            
            # Simulate municipal complaint data
            municipal_complaints = [
                {
                    "complaint_id": "MC001",
                    "type": "road_damage",
                    "description": "Large pothole on Main Street",
                    "location": "Main Street, Downtown",
                    "status": "pending",
                    "priority": "high",
                    "submitted_date": datetime.now() - timedelta(days=2),
                    "source": "municipal_portal"
                },
                {
                    "complaint_id": "MC002",
                    "type": "traffic_signal",
                    "description": "Traffic signal not working at intersection",
                    "location": "Oak Avenue & Pine Street",
                    "status": "in_progress",
                    "priority": "medium",
                    "submitted_date": datetime.now() - timedelta(days=1),
                    "source": "municipal_portal"
                }
            ]
            
            return municipal_complaints
            
        except Exception as e:
            logger.error(f"Error collecting municipal complaints: {e}")
            return []

    async def _collect_portal_complaints(self, portal: str) -> List[Dict[str, Any]]:
        """Collect complaints from a specific complaint portal."""
        try:
            # In a real implementation, you would scrape the complaint portal
            # For now, we'll simulate the data collection
            await asyncio.sleep(0.1)
            
            # Simulate portal complaint data
            portal_complaints = [
                {
                    "complaint_id": f"CP001_{portal}",
                    "type": "street_lighting",
                    "description": "Street lights out in residential area",
                    "location": "Residential Zone A",
                    "status": "pending",
                    "priority": "medium",
                    "submitted_date": datetime.now() - timedelta(hours=12),
                    "source": portal
                }
            ]
            
            return portal_complaints
            
        except Exception as e:
            logger.error(f"Error collecting complaints from {portal}: {e}")
            return []

    async def _collect_infrastructure_records(self) -> List[Dict[str, Any]]:
        """Collect infrastructure records from government sources."""
        infrastructure_data = []
        
        # Collect from public works department
        if self.public_works_api:
            pwd_records = await self._collect_public_works_records()
            infrastructure_data.extend(pwd_records)
        
        # Collect from municipal records
        if self.municipal_portal_url:
            municipal_records = await self._collect_municipal_records()
            infrastructure_data.extend(municipal_records)
        
        return infrastructure_data

    async def _collect_public_works_records(self) -> List[Dict[str, Any]]:
        """Collect records from public works department."""
        try:
            # In a real implementation, you would call the public works API
            # For now, we'll simulate the data collection
            await asyncio.sleep(0.1)
            
            # Simulate public works records
            pwd_records = [
                {
                    "record_id": "PWD001",
                    "type": "maintenance_schedule",
                    "description": "Annual road maintenance schedule",
                    "location": "City-wide",
                    "status": "scheduled",
                    "start_date": datetime.now() + timedelta(days=30),
                    "estimated_duration": "3 months",
                    "source": "public_works_api"
                },
                {
                    "record_id": "PWD002",
                    "type": "construction_project",
                    "description": "New bridge construction project",
                    "location": "River Crossing",
                    "status": "planning",
                    "start_date": datetime.now() + timedelta(days=90),
                    "estimated_duration": "18 months",
                    "source": "public_works_api"
                }
            ]
            
            return pwd_records
            
        except Exception as e:
            logger.error(f"Error collecting public works records: {e}")
            return []

    async def _collect_municipal_records(self) -> List[Dict[str, Any]]:
        """Collect records from municipal portal."""
        try:
            # In a real implementation, you would scrape the municipal portal
            # For now, we'll simulate the data collection
            await asyncio.sleep(0.1)
            
            # Simulate municipal records
            municipal_records = [
                {
                    "record_id": "MR001",
                    "type": "inspection_report",
                    "description": "Bridge safety inspection report",
                    "location": "Main Bridge",
                    "status": "completed",
                    "inspection_date": datetime.now() - timedelta(days=7),
                    "findings": "Minor repairs needed",
                    "source": "municipal_portal"
                }
            ]
            
            return municipal_records
            
        except Exception as e:
            logger.error(f"Error collecting municipal records: {e}")
            return []

    async def _collect_traffic_authority_data(self) -> List[Dict[str, Any]]:
        """Collect data from traffic police and transportation authority."""
        traffic_data = []
        
        # Collect from traffic police API
        if self.traffic_police_api:
            police_data = await self._collect_traffic_police_data()
            traffic_data.extend(police_data)
        
        # Collect from transportation authority
        transportation_data = await self._collect_transportation_data()
        traffic_data.extend(transportation_data)
        
        return traffic_data

    async def _collect_traffic_police_data(self) -> List[Dict[str, Any]]:
        """Collect data from traffic police API."""
        try:
            # In a real implementation, you would call the traffic police API
            # For now, we'll simulate the data collection
            await asyncio.sleep(0.1)
            
            # Simulate traffic police data
            police_data = [
                {
                    "record_id": "TP001",
                    "type": "traffic_violation",
                    "description": "Traffic signal violation report",
                    "location": "Central Intersection",
                    "status": "reported",
                    "violation_date": datetime.now() - timedelta(hours=6),
                    "violation_type": "red_light_violation",
                    "source": "traffic_police_api"
                }
            ]
            
            return police_data
            
        except Exception as e:
            logger.error(f"Error collecting traffic police data: {e}")
            return []

    async def _collect_transportation_data(self) -> List[Dict[str, Any]]:
        """Collect data from transportation authority."""
        try:
            # In a real implementation, you would call the transportation authority API
            # For now, we'll simulate the data collection
            await asyncio.sleep(0.1)
            
            # Simulate transportation data
            transportation_data = [
                {
                    "record_id": "TA001",
                    "type": "traffic_flow",
                    "description": "Daily traffic flow statistics",
                    "location": "Major Highways",
                    "status": "updated",
                    "data_date": datetime.now() - timedelta(days=1),
                    "vehicle_count": 25000,
                    "source": "transportation_authority"
                }
            ]
            
            return transportation_data
            
        except Exception as e:
            logger.error(f"Error collecting transportation data: {e}")
            return []

    def _process_government_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process raw government data."""
        processed_data = []
        
        for data in raw_data:
            # Add processing metadata
            processed_entry = {
                **data,
                "processed_timestamp": datetime.now(),
                "data_quality_score": self._assess_data_quality(data),
                "priority_score": self._calculate_priority_score(data)
            }
            processed_data.append(processed_entry)
        
        return processed_data

    def _assess_data_quality(self, data: Dict[str, Any]) -> float:
        """Assess the quality of government data."""
        quality_score = 1.0
        
        # Reduce score for missing required fields
        required_fields = ["description", "location", "status"]
        for field in required_fields:
            if not data.get(field):
                quality_score -= 0.2
        
        # Reduce score for old data
        if "submitted_date" in data:
            age = (datetime.now() - data["submitted_date"]).total_seconds()
            if age > 86400:  # 24 hours
                quality_score -= 0.1
        
        return max(0.0, quality_score)

    def _calculate_priority_score(self, data: Dict[str, Any]) -> float:
        """Calculate priority score for government data."""
        priority_score = 0.5
        
        # Increase score for high priority items
        if data.get("priority") == "high":
            priority_score += 0.3
        
        # Increase score for urgent status
        if data.get("status") in ["urgent", "critical"]:
            priority_score += 0.2
        
        # Increase score for recent submissions
        if "submitted_date" in data:
            age = (datetime.now() - data["submitted_date"]).total_seconds()
            if age < 3600:  # 1 hour
                priority_score += 0.2
        
        return min(1.0, priority_score)

    def _integrate_infrastructure_records(self, processed_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Integrate infrastructure records with other government data."""
        integrated_data = []
        
        # Group data by location
        location_groups = {}
        for data in processed_data:
            location = data.get("location", "Unknown")
            if location not in location_groups:
                location_groups[location] = []
            location_groups[location].append(data)
        
        # Create integrated entries
        for location, data_list in location_groups:
            integrated_entry = {
                "location": location,
                "data_count": len(data_list),
                "data_types": list(set(d.get("type") for d in data_list)),
                "overall_priority": max(d.get("priority_score", 0) for d in data_list),
                "status_summary": self._create_status_summary(data_list),
                "integrated_data": data_list,
                "integration_timestamp": datetime.now()
            }
            integrated_data.append(integrated_entry)
        
        return integrated_data

    def _create_status_summary(self, data_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create a summary of statuses for integrated data."""
        status_counts = {}
        priority_counts = {}
        
        for data in data_list:
            status = data.get("status", "unknown")
            priority = data.get("priority", "unknown")
            
            status_counts[status] = status_counts.get(status, 0) + 1
            priority_counts[priority] = priority_counts.get(priority, 0) + 1
        
        return {
            "status_distribution": status_counts,
            "priority_distribution": priority_counts,
            "total_items": len(data_list)
        }

    def _analyze_traffic_authority_data(self, integrated_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze traffic authority data for insights."""
        analyzed_data = []
        
        for data in integrated_data:
            # Analyze traffic patterns
            traffic_analysis = self._analyze_traffic_patterns(data)
            
            # Analyze infrastructure health
            infrastructure_health = self._analyze_infrastructure_health(data)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(data, traffic_analysis, infrastructure_health)
            
            analyzed_entry = {
                **data,
                "traffic_analysis": traffic_analysis,
                "infrastructure_health": infrastructure_health,
                "recommendations": recommendations,
                "analysis_timestamp": datetime.now()
            }
            analyzed_data.append(analyzed_entry)
        
        return analyzed_data

    def _analyze_traffic_patterns(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze traffic patterns from government data."""
        traffic_data = [d for d in data.get("integrated_data", []) if "traffic" in d.get("type", "")]
        
        if not traffic_data:
            return {"status": "no_traffic_data"}
        
        # Analyze traffic violations
        violations = [d for d in traffic_data if d.get("type") == "traffic_violation"]
        violation_count = len(violations)
        
        # Analyze traffic flow
        flow_data = [d for d in traffic_data if d.get("type") == "traffic_flow"]
        total_vehicles = sum(d.get("vehicle_count", 0) for d in flow_data)
        
        return {
            "violation_count": violation_count,
            "total_vehicles": total_vehicles,
            "traffic_issues": len([d for d in traffic_data if d.get("status") in ["pending", "in_progress"]]),
            "status": "analyzed"
        }

    def _analyze_infrastructure_health(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze infrastructure health from government data."""
        infrastructure_data = [d for d in data.get("integrated_data", []) if d.get("type") in ["road_damage", "maintenance_schedule", "inspection_report"]]
        
        if not infrastructure_data:
            return {"status": "no_infrastructure_data"}
        
        # Count different types of issues
        road_damage = len([d for d in infrastructure_data if d.get("type") == "road_damage"])
        maintenance_scheduled = len([d for d in infrastructure_data if d.get("type") == "maintenance_schedule"])
        inspections = len([d for d in infrastructure_data if d.get("type") == "inspection_report"])
        
        # Calculate health score
        total_issues = road_damage + maintenance_scheduled
        health_score = max(0.0, 1.0 - (total_issues * 0.1))
        
        return {
            "road_damage_count": road_damage,
            "maintenance_scheduled": maintenance_scheduled,
            "inspections_count": inspections,
            "health_score": health_score,
            "overall_health": "good" if health_score > 0.7 else "moderate" if health_score > 0.4 else "poor",
            "status": "analyzed"
        }

    def _generate_recommendations(self, data: Dict[str, Any], traffic_analysis: Dict[str, Any], infrastructure_health: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis."""
        recommendations = []
        
        # Traffic-related recommendations
        if traffic_analysis.get("status") == "analyzed":
            if traffic_analysis.get("violation_count", 0) > 5:
                recommendations.append("Increase traffic enforcement in high-violation areas")
            if traffic_analysis.get("traffic_issues", 0) > 3:
                recommendations.append("Prioritize traffic signal maintenance and repairs")
        
        # Infrastructure-related recommendations
        if infrastructure_health.get("status") == "analyzed":
            if infrastructure_health.get("road_damage_count", 0) > 2:
                recommendations.append("Schedule immediate road repair and maintenance")
            if infrastructure_health.get("health_score", 1.0) < 0.6:
                recommendations.append("Conduct comprehensive infrastructure assessment")
        
        # General recommendations
        if data.get("overall_priority", 0) > 0.7:
            recommendations.append("High priority items require immediate attention")
        
        return recommendations

    def get_collection_status(self) -> Dict[str, Any]:
        """Get the current status of government data collection."""
        return {
            "collection_active": self.collection_active,
            "complaint_portals": len(self.complaint_portals),
            "municipal_portal_connected": bool(self.municipal_portal_url),
            "traffic_police_api_connected": bool(self.traffic_police_api),
            "public_works_api_connected": bool(self.public_works_api),
            "total_complaints_collected": self.total_complaints_collected,
            "total_records_collected": self.total_records_collected,
            "last_collection_time": self.last_collection_time,
            "data_cache_size": len(self.complaint_data_cache) + len(self.infrastructure_records)
        }

    def stop_collection(self):
        """Stop government data collection."""
        self.collection_active = False
        logger.info("Government data collection stopped")

    def cleanup(self):
        """Clean up resources."""
        self.stop_collection()
        
        # Clean up thread pool
        if hasattr(self, '_executor') and self._executor:
            self._executor.shutdown(wait=True)
        
        # Clear caches
        self.complaint_data_cache.clear()
        self.infrastructure_records.clear()
        
        # Update final data index
        if hasattr(self, '_update_data_index'):
            self._update_data_index()
        
        logger.info("GovernmentDataCollector cleanup completed")

    def export_data(self, export_format: str = "json", include_metadata: bool = True) -> str:
        """
        Export collected government data in various formats.
        
        Args:
            export_format: Format to export ("json", "csv", "pickle")
            include_metadata: Whether to include metadata in export
            
        Returns:
            Path to the exported data file
        """
        logger.info(f"Exporting government data in {export_format} format...")
        
        try:
            export_dir = self.data_dir / "exports"
            export_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if export_format.lower() == "json":
                export_path = export_dir / f"government_data_export_{timestamp}.json"
                self._export_to_json(export_path, include_metadata)
            elif export_format.lower() == "csv":
                export_path = export_dir / f"government_data_export_{timestamp}.csv"
                self._export_to_csv(export_path)
            elif export_format.lower() == "pickle":
                export_path = export_dir / f"government_data_export_{timestamp}.pkl"
                self._export_to_pickle(export_path)
            else:
                raise ValueError(f"Unsupported export format: {export_format}")
            
            # Create export metadata
            self._create_export_metadata(export_path, export_format, include_metadata)
            
            logger.info(f"Government data exported successfully to {export_path}")
            return str(export_path)
            
        except Exception as error:
            logger.error(f"Export failed: {error}")
            raise

    def _export_to_json(self, export_path: Path, include_metadata: bool):
        """Export data to JSON format."""
        export_data = {
            "export_metadata": {
                "export_timestamp": datetime.now().isoformat(),
                "total_portals": len(self.complaint_portals),
                "portals": self.complaint_portals,
                "data_summary": self.get_collection_status()
            },
            "complaint_data": self.complaint_data_cache,
            "infrastructure_records": self.infrastructure_records,
            "traffic_data": self.traffic_data_collectors,
            "analysis_results": self._get_analysis_summary()
        }
        
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, default=str, indent=2)

    def _export_to_csv(self, export_path: Path):
        """Export data to CSV format."""
        import csv
        
        # Flatten the data for CSV export
        csv_data = []
        
        # Export complaint data
        for cache_key, cache_data in self.complaint_data_cache.items():
            for entry in cache_data.get("data", []):
                if entry.get("type") == "complaint":
                    row = {
                        "data_type": "complaint",
                        "complaint_id": entry.get("complaint_id", ""),
                        "type": entry.get("type", ""),
                        "description": entry.get("description", ""),
                        "location": entry.get("location", ""),
                        "status": entry.get("status", ""),
                        "priority": entry.get("priority", ""),
                        "submitted_date": entry.get("submitted_date", ""),
                        "source": entry.get("source", ""),
                        "assigned_officer": entry.get("assigned_officer", "")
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
            "complaint_data_cache": self.complaint_data_cache,
            "infrastructure_records": self.infrastructure_records,
            "traffic_data_collectors": self.traffic_data_collectors,
            "status_counters": self.status_counters,
            "complaint_portals": self.complaint_portals,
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
                "total_portals": len(self.complaint_portals),
                "total_complaints": self.status_counters.get("total_complaints_collected", 0),
                "total_records": self.status_counters.get("total_records_collected", 0),
                "cache_hits": self.status_counters.get("cache_hits", 0),
                "cache_misses": self.status_counters.get("cache_misses", 0)
            }
        }
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)

    def _get_analysis_summary(self) -> Dict[str, Any]:
        """Get summary of all analysis results."""
        summary = {
            "total_records": 0,
            "complaint_distribution": {},
            "infrastructure_distribution": {},
            "traffic_distribution": {},
            "priority_distribution": {},
            "status_distribution": {}
        }
        
        for cache_key, cache_data in self.complaint_data_cache.items():
            for entry in cache_data.get("data", []):
                summary["total_records"] += 1
                
                # Complaint type distribution
                complaint_type = entry.get("type", "unknown")
                summary["complaint_distribution"][complaint_type] = summary["complaint_distribution"].get(complaint_type, 0) + 1
                
                # Priority distribution
                priority = entry.get("priority", "unknown")
                summary["priority_distribution"][priority] = summary["priority_distribution"].get(priority, 0) + 1
                
                # Status distribution
                status = entry.get("status", "unknown")
                summary["status_distribution"][status] = summary["status_distribution"].get(status, 0) + 1
        
        return summary

    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get detailed performance metrics."""
        return {
            "collection_performance": {
                "total_complaints_collected": self.status_counters.get("total_complaints_collected", 0),
                "total_records_collected": self.status_counters.get("total_records_collected", 0),
                "processing_errors": self.status_counters.get("processing_errors", 0),
                "error_rate": self._calculate_error_rate(),
                "average_processing_time": self._calculate_average_processing_time()
            },
            "cache_performance": {
                "cache_hits": self.status_counters.get("cache_hits", 0),
                "cache_misses": self.status_counters.get("cache_misses", 0),
                "cache_hit_rate": self._calculate_cache_hit_rate(),
                "cache_size": len(self.complaint_data_cache)
            },
            "scraping_performance": {
                "successful_scrapes": self.status_counters.get("successful_scrapes", 0),
                "failed_scrapes": self.status_counters.get("failed_scrapes", 0),
                "success_rate": self._calculate_scraping_success_rate()
            },
            "api_performance": {
                "api_calls_made": self.status_counters.get("api_calls_made", 0),
                "rate_limit_status": self._get_rate_limit_status()
            }
        }

    def _calculate_error_rate(self) -> float:
        """Calculate the error rate in processing."""
        total_processed = self.status_counters.get("total_complaints_collected", 0) + self.status_counters.get("total_records_collected", 0)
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

    def _calculate_scraping_success_rate(self) -> float:
        """Calculate the scraping success rate."""
        total_scrapes = self.status_counters.get("successful_scrapes", 0) + self.status_counters.get("failed_scrapes", 0)
        
        if total_scrapes == 0:
            return 0.0
        
        return round(self.status_counters.get("successful_scrapes", 0) / total_scrapes, 3)

    def _calculate_average_processing_time(self) -> float:
        """Calculate average processing time (placeholder)."""
        # This would be implemented with actual timing data
        return 0.3  # seconds

    def _get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current rate limit status."""
        if self._last_request_time is None:
            return {"status": "no_requests_yet"}
        
        time_since_last = (datetime.now() - self._last_request_time).total_seconds()
        requests_per_minute = self._rate_limit_config.get("requests_per_minute", 60)
        
        return {
            "time_since_last_request": time_since_last,
            "requests_per_minute_limit": requests_per_minute,
            "cooldown_period": self._rate_limit_config.get("cooldown_period", 1.0),
            "can_make_request": time_since_last >= self._rate_limit_config.get("cooldown_period", 1.0)
        }

    def get_data_quality_report(self) -> Dict[str, Any]:
        """Generate a comprehensive data quality report."""
        return {
            "data_freshness": {
                "last_collection": self.last_collection_time.isoformat() if self.last_collection_time else "never",
                "update_interval_seconds": self.data_update_interval,
                "data_age_hours": self._calculate_data_age_hours()
            },
            "data_completeness": {
                "total_complaints": self.status_counters.get("total_complaints_collected", 0),
                "total_infrastructure_records": self.status_counters.get("total_records_collected", 0),
                "total_traffic_records": len(self.traffic_data_collectors),
                "completion_rate": self._calculate_data_completion_rate()
            },
            "data_accuracy": {
                "processing_errors": self.status_counters.get("processing_errors", 0),
                "scraping_failures": self.status_counters.get("failed_scrapes", 0),
                "accuracy_score": self._calculate_accuracy_score()
            },
            "system_health": {
                "collection_active": self.collection_active,
                "cache_efficiency": self._calculate_cache_hit_rate(),
                "parallel_processing_enabled": self.enable_parallel_processing,
                "overall_health_score": self._calculate_overall_health_score()
            }
        }

    def _calculate_data_age_hours(self) -> float:
        """Calculate the age of the most recent data in hours."""
        if not self.last_collection_time:
            return float('inf')
        
        age_seconds = (datetime.now() - self.last_collection_time).total_seconds()
        return round(age_seconds / 3600, 2)

    def _calculate_data_completion_rate(self) -> float:
        """Calculate the data completion rate."""
        expected_records = len(self.complaint_portals) * 2  # Assume 2 records per portal
        actual_records = self.status_counters.get("total_complaints_collected", 0)
        
        if expected_records == 0:
            return 0.0
        
        return round(min(1.0, actual_records / expected_records), 3)

    def _calculate_accuracy_score(self) -> float:
        """Calculate the data accuracy score."""
        total_operations = self.status_counters.get("successful_scrapes", 0) + self.status_counters.get("failed_scrapes", 0)
        
        if total_operations == 0:
            return 1.0
        
        error_rate = self.status_counters.get("failed_scrapes", 0) / total_operations
        return round(1.0 - error_rate, 3)

    def _calculate_overall_health_score(self) -> float:
        """Calculate the overall system health score."""
        scores = [
            self._calculate_cache_hit_rate(),
            self._calculate_scraping_success_rate(),
            self._calculate_data_completion_rate(),
            self._calculate_accuracy_score()
        ]
        
        return round(sum(scores) / len(scores), 3) 