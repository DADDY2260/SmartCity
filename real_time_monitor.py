"""
Real-Time Infrastructure Monitor for Mumbai
==========================================

This module provides real-time monitoring capabilities for Mumbai's infrastructure,
including traffic, weather, citizen complaints, and infrastructure status.

Features:
- Real-time data collection from multiple sources
- Mumbai-specific infrastructure monitoring
- Live traffic pattern analysis
- Weather impact assessment
- Citizen complaint sentiment analysis
- Infrastructure health monitoring
"""

# Load environment variables from .env file
from dotenv import load_dotenv
from pathlib import Path

# Load .env from project root
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

import asyncio
import aiohttp
import logging
import json
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import psutil
import redis
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import numpy as np
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class MumbaiTrafficData:
    """Mumbai traffic data structure."""
    timestamp: str
    location: str
    congestion_level: float  # 0-1 scale
    average_speed: float  # km/h
    vehicle_count: int
    incident_count: int
    road_condition: str  # good, fair, poor, critical

@dataclass
class MumbaiWeatherData:
    """Mumbai weather data structure."""
    timestamp: str
    temperature: float  # Celsius
    humidity: float  # Percentage
    rainfall: float  # mm
    wind_speed: float  # km/h
    visibility: float  # km
    air_quality_index: int
    weather_condition: str

@dataclass
class MumbaiComplaintData:
    """Mumbai citizen complaint data structure."""
    timestamp: str
    complaint_id: str
    category: str  # road, water, power, waste, transport
    location: str
    description: str
    severity: str  # low, medium, high, critical
    status: str  # pending, in_progress, resolved
    sentiment_score: float  # -1 to 1

@dataclass
class MumbaiInfrastructureStatus:
    """Mumbai infrastructure status data structure."""
    timestamp: str
    road_network_health: float  # 0-100
    water_supply_status: str  # operational, degraded, critical
    power_grid_status: str  # stable, unstable, outage
    waste_management_efficiency: float  # 0-100
    public_transport_status: str  # normal, delayed, disrupted
    emergency_services_status: str  # available, busy, overwhelmed

class RealTimeInfrastructureMonitor:
    """
    Real-time infrastructure monitoring system for Mumbai.
    
    This class provides comprehensive real-time monitoring capabilities
    for Mumbai's critical infrastructure systems.
    """
    
    def __init__(self):
        """Initialize the real-time monitor."""
        self.logger = logging.getLogger(__name__)
        self.session = None
        self.redis_client = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Mumbai-specific data sources
        self.data_sources = {
            'mumbai_traffic': 'https://api.mumbai.gov.in/traffic/current',
            'mumbai_weather': 'openweather',
            'mumbai_complaints': 'https://api.mumbai.gov.in/complaints/recent',
            'mumbai_roads': 'https://api.mumbai.gov.in/infrastructure/roads/status',
            'mumbai_water': 'https://api.mumbai.gov.in/infrastructure/water/status',
            'mumbai_power': 'https://api.mumbai.gov.in/infrastructure/power/status',
            'mumbai_waste': 'https://api.mumbai.gov.in/infrastructure/waste/status',
            'mumbai_transport': 'https://api.mumbai.gov.in/transport/status'
        }
        
        # Mumbai-specific monitoring parameters
        self.mumbai_parameters = {
            'critical_locations': [
                'Bandra Kurla Complex', 'Nariman Point', 'Andheri', 'Bandra West',
                'Juhu', 'Worli', 'Colaba', 'Fort', 'Churchgate', 'Marine Drive'
            ],
            'monsoon_monitoring': True,
            'peak_hour_thresholds': {
                'morning': {'start': '07:00', 'end': '10:00'},
                'evening': {'start': '17:00', 'end': '20:00'}
            },
            'infrastructure_health_thresholds': {
                'road_network': {'warning': 70, 'critical': 50},
                'water_supply': {'warning': 80, 'critical': 60},
                'power_grid': {'warning': 85, 'critical': 70},
                'waste_management': {'warning': 75, 'critical': 55}
            }
        }
        
        # Real-time data storage
        self.latest_data = {}
        self.data_history = []
        self.alert_history = []
        
        # Performance metrics
        self.collection_stats = {
            'total_collections': 0,
            'successful_collections': 0,
            'failed_collections': 0,
            'last_collection_time': None,
            'average_collection_time': 0.0
        }
        
        self.logger.info("RealTimeInfrastructureMonitor initialized for Mumbai")
    
    async def initialize(self):
        """Initialize the monitor system."""
        try:
            # Initialize HTTP session
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={'User-Agent': 'Mumbai-Infrastructure-Monitor/1.0'}
            )
            
            # Initialize Redis connection (if available)
            try:
                # Support REDIS_URL from environment (for Render, Heroku, etc.)
                redis_url = os.getenv("REDIS_URL")
                if redis_url:
                    self.redis_client = redis.Redis.from_url(redis_url)
                else:
                    # Fallback to localhost for local development
                    redis_host = os.getenv("REDIS_HOST", "localhost")
                    redis_port = int(os.getenv("REDIS_PORT", 6379))
                    redis_db = int(os.getenv("REDIS_DB", 0))
                    self.redis_client = redis.Redis(host=redis_host, port=redis_port, db=redis_db)
                
                self.redis_client.ping()
                self.logger.info("Redis connection established")
            except Exception as e:
                self.logger.warning(f"Redis connection failed: {e}")
                self.logger.info("Continuing without Redis (caching disabled)")
                self.redis_client = None
            
            self.logger.info("RealTimeInfrastructureMonitor initialization completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Initialization failed: {e}")
            return False
    
    async def collect_all_data(self) -> Dict[str, Any]:
        """
        Collect real-time data from all Mumbai infrastructure sources.
        
        Returns:
            Dictionary containing all collected data
        """
        start_time = time.time()
        collection_results = {}
        
        try:
            # Collect data concurrently from all sources
            tasks = [
                self._collect_traffic_data(),
                self._collect_weather_data(),
                self._collect_complaints_data(),
                self._collect_infrastructure_status(),
                self._collect_water_status(),
                self._collect_power_status(),
                self._collect_waste_status(),
                self._collect_transport_status()
            ]
            
            # Execute all collection tasks concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for i, result in enumerate(results):
                source_name = list(self.data_sources.keys())[i]
                if isinstance(result, Exception):
                    self.logger.error(f"Data collection failed for {source_name}: {result}")
                    collection_results[source_name] = {'error': str(result), 'status': 'failed'}
                else:
                    collection_results[source_name] = result
            
            # Update collection statistics
            collection_time = time.time() - start_time
            self._update_collection_stats(collection_time, len(collection_results))
            
            # Store latest data
            self.latest_data = collection_results
            self.data_history.append({
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'data': collection_results,
                'collection_time': collection_time
            })
            
            # Generate real-time alerts
            await self._generate_alerts(collection_results)
            
            self.logger.info(f"Data collection completed in {collection_time:.2f}s")
            return collection_results
            
        except Exception as e:
            self.logger.error(f"Data collection failed: {e}")
            return {'error': str(e), 'status': 'failed'}
    
    async def _collect_traffic_data(self) -> Dict[str, Any]:
        """Collect real-time traffic data for Mumbai."""
        try:
            # Simulate real-time traffic data collection
            # In production, this would connect to actual Mumbai traffic APIs
            
            traffic_data = []
            for location in self.mumbai_parameters['critical_locations']:
                # Simulate traffic conditions based on time and location
                current_hour = datetime.now().hour
                is_peak_hour = (
                    (7 <= current_hour <= 10) or  # Morning peak
                    (17 <= current_hour <= 20)    # Evening peak
                )
                
                # Generate realistic traffic data
                congestion_level = np.random.uniform(0.3, 0.9) if is_peak_hour else np.random.uniform(0.1, 0.5)
                average_speed = np.random.uniform(15, 45) if is_peak_hour else np.random.uniform(40, 80)
                vehicle_count = int(np.random.uniform(100, 500) if is_peak_hour else np.random.uniform(20, 150))
                incident_count = int(np.random.uniform(0, 3))
                
                # Road condition based on monsoon and usage
                road_conditions = ['good', 'fair', 'poor', 'critical']
                road_weights = [0.4, 0.3, 0.2, 0.1]
                road_condition = np.random.choice(road_conditions, p=road_weights)
                
                traffic_data.append(MumbaiTrafficData(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    location=location,
                    congestion_level=congestion_level,
                    average_speed=average_speed,
                    vehicle_count=vehicle_count,
                    incident_count=incident_count,
                    road_condition=road_condition
                ))
            
            return {
                'status': 'success',
                'data': [asdict(td) for td in traffic_data],
                'summary': {
                    'total_locations': len(traffic_data),
                    'average_congestion': np.mean([td.congestion_level for td in traffic_data]),
                    'total_incidents': sum([td.incident_count for td in traffic_data]),
                    'critical_roads': len([td for td in traffic_data if td.road_condition == 'critical'])
                }
            }
            
        except Exception as e:
            self.logger.error(f"Traffic data collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_weather_data(self) -> Dict[str, Any]:
        """Collect real-time weather data for Mumbai.
        If OPENWEATHER_API_KEY is set, fetch live data; otherwise use realistic fallback.
        """
        try:
            api_key = os.getenv("OPENWEATHER_API_KEY")
            if api_key and self.session:
                self.logger.info("🌤️ Using OpenWeather API for live weather data")
                # Prefer metric units; Mumbai coordinates approx 19.0760, 72.8777
                url = (
                    f"https://api.openweathermap.org/data/2.5/weather?lat=19.0760&lon=72.8777"
                    f"&appid={api_key}&units=metric"
                )
                async with self.session.get(url) as resp:
                    if resp.status == 200:
                        self.logger.info("✅ Successfully fetched live weather data from OpenWeather")
                        raw = await resp.json()
                        temperature = float(raw.get('main', {}).get('temp', 0.0))
                        humidity = float(raw.get('main', {}).get('humidity', 0.0))
                        wind_speed = float(raw.get('wind', {}).get('speed', 0.0)) * 3.6  # m/s to km/h
                        visibility = float(raw.get('visibility', 0)) / 1000.0  # m to km
                        weather_condition = (raw.get('weather', [{}])[0].get('main') or 'clear').lower()
                        # Rainfall from last 1h if available
                        rainfall = float(raw.get('rain', {}).get('1h', 0.0))
                        # AQI not in current endpoint; keep placeholder from fallback pattern
                        air_quality_index = 0

                        weather_data = MumbaiWeatherData(
                            timestamp=datetime.now(timezone.utc).isoformat(),
                            temperature=temperature,
                            humidity=humidity,
                            rainfall=rainfall,
                            wind_speed=wind_speed,
                            visibility=visibility,
                            air_quality_index=air_quality_index,
                            weather_condition=weather_condition
                        )

                        # Monsoon alert logic
                        current_month = datetime.now().month
                        is_monsoon = 6 <= current_month <= 9

                        return {
                            'status': 'success',
                            'data': asdict(weather_data),
                            'monsoon_alert': is_monsoon and rainfall > 20,
                            'air_quality_alert': False
                        }
                    else:
                        self.logger.warning(f"OpenWeather response {resp.status}; using fallback")

            # Fallback realistic simulator if no API key or bad response
            current_month = datetime.now().month
            is_monsoon = 6 <= current_month <= 9
            if is_monsoon:
                temperature = np.random.uniform(25, 32)
                humidity = np.random.uniform(80, 95)
                rainfall = np.random.uniform(0, 50)
                visibility = np.random.uniform(2, 8)
                weather_condition = np.random.choice(['rainy', 'cloudy', 'overcast'])
            else:
                temperature = np.random.uniform(28, 38)
                humidity = np.random.uniform(60, 80)
                rainfall = np.random.uniform(0, 5)
                visibility = np.random.uniform(8, 15)
                weather_condition = np.random.choice(['sunny', 'partly_cloudy', 'clear'])

            wind_speed = np.random.uniform(5, 25)
            air_quality_index = int(np.random.uniform(50, 150))

            weather_data = MumbaiWeatherData(
                timestamp=datetime.now(timezone.utc).isoformat(),
                temperature=temperature,
                humidity=humidity,
                rainfall=rainfall,
                wind_speed=wind_speed,
                visibility=visibility,
                air_quality_index=air_quality_index,
                weather_condition=weather_condition
            )

            return {
                'status': 'success',
                'data': asdict(weather_data),
                'monsoon_alert': is_monsoon and rainfall > 20,
                'air_quality_alert': air_quality_index > 100
            }

        except Exception as e:
            self.logger.error(f"Weather data collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_complaints_data(self) -> Dict[str, Any]:
        """Collect real-time citizen complaints data for Mumbai."""
        try:
            # Simulate real-time complaints data
            # In production, this would connect to Mumbai government complaint APIs
            
            complaint_categories = ['road', 'water', 'power', 'waste', 'transport']
            severity_levels = ['low', 'medium', 'high', 'critical']
            status_options = ['pending', 'in_progress', 'resolved']
            
            # Generate realistic complaints data
            complaints = []
            for i in range(np.random.randint(5, 15)):
                category = np.random.choice(complaint_categories)
                location = np.random.choice(self.mumbai_parameters['critical_locations'])
                severity = np.random.choice(severity_levels, p=[0.3, 0.4, 0.2, 0.1])
                status = np.random.choice(status_options, p=[0.4, 0.3, 0.3])
                
                # Generate realistic complaint descriptions
                descriptions = {
                    'road': ['Pothole on main road', 'Broken street light', 'Road flooding', 'Traffic signal not working'],
                    'water': ['Water leakage', 'Low water pressure', 'Water contamination', 'Pipeline burst'],
                    'power': ['Power outage', 'Voltage fluctuation', 'Street light not working', 'Electrical hazard'],
                    'waste': ['Garbage not collected', 'Overflowing bins', 'Illegal dumping', 'Bad odor'],
                    'transport': ['Bus delay', 'Train overcrowding', 'Auto rickshaw overcharging', 'Metro breakdown']
                }
                
                description = np.random.choice(descriptions[category])
                sentiment_score = np.random.uniform(-0.8, -0.2)  # Generally negative for complaints
                
                complaint = MumbaiComplaintData(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    complaint_id=f"COMP_{int(time.time())}_{i}",
                    category=category,
                    location=location,
                    description=description,
                    severity=severity,
                    status=status,
                    sentiment_score=sentiment_score
                )
                
                complaints.append(complaint)
            
            return {
                'status': 'success',
                'data': [asdict(c) for c in complaints],
                'summary': {
                    'total_complaints': len(complaints),
                    'by_category': {cat: len([c for c in complaints if c.category == cat]) for cat in complaint_categories},
                    'by_severity': {sev: len([c for c in complaints if c.severity == sev]) for sev in severity_levels},
                    'by_status': {stat: len([c for c in complaints if c.status == stat]) for stat in status_options},
                    'average_sentiment': np.mean([c.sentiment_score for c in complaints])
                }
            }
            
        except Exception as e:
            self.logger.error(f"Complaints data collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_infrastructure_status(self) -> Dict[str, Any]:
        """Collect real-time infrastructure status for Mumbai."""
        try:
            # Simulate real-time infrastructure status
            # In production, this would connect to Mumbai infrastructure APIs
            
            # Generate realistic infrastructure health scores
            road_network_health = np.random.uniform(60, 85)
            waste_management_efficiency = np.random.uniform(70, 90)
            
            # Determine status based on health scores
            def get_status(health_score, thresholds):
                if health_score >= thresholds['warning']:
                    return 'operational'
                elif health_score >= thresholds['critical']:
                    return 'degraded'
                else:
                    return 'critical'
            
            road_status = get_status(road_network_health, self.mumbai_parameters['infrastructure_health_thresholds']['road_network'])
            waste_status = get_status(waste_management_efficiency, self.mumbai_parameters['infrastructure_health_thresholds']['waste_management'])
            
            # Simulate other infrastructure statuses
            water_status = np.random.choice(['operational', 'degraded', 'critical'], p=[0.7, 0.2, 0.1])
            power_status = np.random.choice(['stable', 'unstable', 'outage'], p=[0.8, 0.15, 0.05])
            transport_status = np.random.choice(['normal', 'delayed', 'disrupted'], p=[0.6, 0.3, 0.1])
            emergency_status = np.random.choice(['available', 'busy', 'overwhelmed'], p=[0.8, 0.15, 0.05])
            
            infrastructure_status = MumbaiInfrastructureStatus(
                timestamp=datetime.now(timezone.utc).isoformat(),
                road_network_health=road_network_health,
                water_supply_status=water_status,
                power_grid_status=power_status,
                waste_management_efficiency=waste_management_efficiency,
                public_transport_status=transport_status,
                emergency_services_status=emergency_status
            )
            
            return {
                'status': 'success',
                'data': asdict(infrastructure_status),
                'alerts': {
                    'road_critical': road_status == 'critical',
                    'water_critical': water_status == 'critical',
                    'power_outage': power_status == 'outage',
                    'transport_disrupted': transport_status == 'disrupted',
                    'emergency_overwhelmed': emergency_status == 'overwhelmed'
                }
            }
            
        except Exception as e:
            self.logger.error(f"Infrastructure status collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_water_status(self) -> Dict[str, Any]:
        """Collect real-time water supply status for Mumbai."""
        try:
            # Simulate water supply monitoring data
            water_data = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'reservoir_levels': {
                    'Vihar': np.random.uniform(60, 90),
                    'Tulsi': np.random.uniform(70, 95),
                    'Powai': np.random.uniform(50, 80),
                    'Tansa': np.random.uniform(65, 85)
                },
                'pipeline_pressure': np.random.uniform(2.5, 4.5),  # bar
                'water_quality': {
                    'turbidity': np.random.uniform(0.1, 2.0),  # NTU
                    'ph': np.random.uniform(6.8, 7.5),
                    'chlorine': np.random.uniform(0.5, 2.0)  # mg/L
                },
                'leakage_incidents': np.random.randint(0, 5),
                'supply_hours': np.random.uniform(18, 24)  # hours per day
            }
            
            return {
                'status': 'success',
                'data': water_data,
                'alerts': {
                    'low_reservoir': any(level < 70 for level in water_data['reservoir_levels'].values()),
                    'high_turbidity': water_data['water_quality']['turbidity'] > 1.5,
                    'pressure_low': water_data['pipeline_pressure'] < 3.0
                }
            }
            
        except Exception as e:
            self.logger.error(f"Water status collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_power_status(self) -> Dict[str, Any]:
        """Collect real-time power grid status for Mumbai."""
        try:
            # Simulate power grid monitoring data
            power_data = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'grid_frequency': np.random.uniform(49.8, 50.2),  # Hz
                'voltage_levels': {
                    'transmission': np.random.uniform(220, 400),  # kV
                    'distribution': np.random.uniform(11, 33),    # kV
                    'consumer': np.random.uniform(220, 240)      # V
                },
                'load_distribution': {
                    'residential': np.random.uniform(30, 45),    # %
                    'commercial': np.random.uniform(25, 35),    # %
                    'industrial': np.random.uniform(20, 30),    # %
                    'other': np.random.uniform(5, 15)          # %
                },
                'outage_incidents': np.random.randint(0, 3),
                'maintenance_scheduled': np.random.choice([True, False], p=[0.2, 0.8])
            }
            
            return {
                'status': 'success',
                'data': power_data,
                'alerts': {
                    'frequency_deviation': abs(power_data['grid_frequency'] - 50) > 0.1,
                    'voltage_fluctuation': any(abs(v - 220) > 20 for v in power_data['voltage_levels'].values()),
                    'high_load': sum(power_data['load_distribution'].values()) > 100
                }
            }
            
        except Exception as e:
            self.logger.error(f"Power status collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_waste_status(self) -> Dict[str, Any]:
        """Collect real-time waste management status for Mumbai."""
        try:
            # Simulate waste management monitoring data
            waste_data = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'collection_efficiency': np.random.uniform(75, 95),  # %
                'processing_capacity': np.random.uniform(80, 100),   # %
                'landfill_utilization': np.random.uniform(60, 85),   # %
                'recycling_rate': np.random.uniform(15, 30),        # %
                'collection_schedule': {
                    'residential': 'daily',
                    'commercial': 'twice_daily',
                    'industrial': 'as_needed'
                },
                'vehicle_fleet': {
                    'total_vehicles': 150,
                    'operational': np.random.randint(130, 150),
                    'maintenance': np.random.randint(5, 20)
                },
                'bin_status': {
                    'total_bins': 5000,
                    'empty': np.random.randint(3000, 4000),
                    'half_full': np.random.randint(800, 1200),
                    'overflowing': np.random.randint(50, 200)
                }
            }
            
            return {
                'status': 'success',
                'data': waste_data,
                'alerts': {
                    'low_efficiency': waste_data['collection_efficiency'] < 80,
                    'high_landfill': waste_data['landfill_utilization'] > 80,
                    'overflowing_bins': waste_data['bin_status']['overflowing'] > 150
                }
            }
            
        except Exception as e:
            self.logger.error(f"Waste status collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _collect_transport_status(self) -> Dict[str, Any]:
        """Collect real-time public transport status for Mumbai."""
        try:
            # Simulate public transport monitoring data
            transport_data = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'local_trains': {
                    'total_running': 200,
                    'on_time': np.random.randint(160, 190),
                    'delayed': np.random.randint(10, 30),
                    'cancelled': np.random.randint(0, 5),
                    'crowding_level': np.random.uniform(60, 95)  # %
                },
                'buses': {
                    'total_running': 4000,
                    'on_time': np.random.randint(3200, 3600),
                    'delayed': np.random.randint(300, 600),
                    'breakdowns': np.random.randint(10, 30)
                },
                'metro': {
                    'total_running': 50,
                    'on_time': np.random.randint(45, 50),
                    'delayed': np.random.randint(0, 5),
                    'crowding_level': np.random.uniform(40, 80)  # %
                },
                'auto_rickshaws': {
                    'available': np.random.randint(8000, 12000),
                    'average_fare': np.random.uniform(25, 45)  # INR per km
                }
            }
            
            return {
                'status': 'success',
                'data': transport_data,
                'alerts': {
                    'train_delays': transport_data['local_trains']['delayed'] > 20,
                    'bus_breakdowns': transport_data['buses']['breakdowns'] > 20,
                    'high_crowding': transport_data['local_trains']['crowding_level'] > 90
                }
            }
            
        except Exception as e:
            self.logger.error(f"Transport status collection failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def _generate_alerts(self, data: Dict[str, Any]):
        """Generate real-time alerts based on collected data."""
        try:
            alerts = []
            current_time = datetime.now(timezone.utc).isoformat()
            
            # Traffic alerts
            if 'mumbai_traffic' in data and data['mumbai_traffic'].get('status') == 'success':
                traffic_data = data['mumbai_traffic']
                if 'summary' in traffic_data:
                    if traffic_data['summary'].get('average_congestion', 0) > 0.8:
                        alerts.append({
                            'timestamp': current_time,
                            'type': 'traffic_congestion',
                            'severity': 'high',
                            'message': f"High traffic congestion detected. Average: {traffic_data['summary']['average_congestion']:.2f}",
                            'data': traffic_data['summary']
                        })
                    
                    if traffic_data['summary'].get('critical_roads', 0) > 0:
                        alerts.append({
                            'timestamp': current_time,
                            'type': 'road_condition',
                            'severity': 'critical',
                            'message': f"Critical road conditions detected in {traffic_data['summary']['critical_roads']} locations",
                            'data': traffic_data['summary']
                        })
            
            # Weather alerts
            if 'mumbai_weather' in data and data['mumbai_weather'].get('status') == 'success':
                weather_data = data['mumbai_weather']
                if weather_data.get('monsoon_alert'):
                    alerts.append({
                        'timestamp': current_time,
                        'type': 'monsoon_alert',
                        'severity': 'high',
                        'message': f"Heavy rainfall detected: {weather_data['data']['rainfall']:.1f}mm",
                        'data': weather_data['data']
                    })
                
                if weather_data.get('air_quality_alert'):
                    alerts.append({
                        'timestamp': current_time,
                        'type': 'air_quality',
                        'severity': 'medium',
                        'message': f"Poor air quality: AQI {weather_data['data']['air_quality_index']}",
                        'data': weather_data['data']
                    })
            
            # Infrastructure alerts
            if 'mumbai_infrastructure_status' in data and data['mumbai_infrastructure_status'].get('status') == 'success':
                infra_data = data['mumbai_infrastructure_status']
                if 'alerts' in infra_data:
                    for alert_type, is_alert in infra_data['alerts'].items():
                        if is_alert:
                            alert_messages = {
                                'road_critical': 'Critical road network conditions detected',
                                'water_critical': 'Critical water supply issues detected',
                                'power_outage': 'Power grid outage detected',
                                'transport_disrupted': 'Public transport disruption detected',
                                'emergency_overwhelmed': 'Emergency services overwhelmed'
                            }
                            
                            alerts.append({
                                'timestamp': current_time,
                                'type': alert_type,
                                'severity': 'critical',
                                'message': alert_messages.get(alert_type, f"Alert: {alert_type}"),
                                'data': infra_data['data']
                            })
            
            # Store alerts
            if alerts:
                self.alert_history.extend(alerts)
                
                # Store in Redis if available
                if self.redis_client:
                    for alert in alerts:
                        alert_key = f"mumbai_alert_{int(time.time())}"
                        self.redis_client.setex(alert_key, 3600, json.dumps(alert))  # 1 hour TTL
                
                self.logger.info(f"Generated {len(alerts)} alerts")
            
        except Exception as e:
            self.logger.error(f"Alert generation failed: {e}")
    
    def _update_collection_stats(self, collection_time: float, success_count: int):
        """Update data collection statistics."""
        self.collection_stats['total_collections'] += 1
        self.collection_stats['successful_collections'] += success_count
        self.collection_stats['failed_collections'] += (len(self.data_sources) - success_count)
        self.collection_stats['last_collection_time'] = datetime.now(timezone.utc).isoformat()
        
        # Update average collection time
        current_avg = self.collection_stats['average_collection_time']
        total_collections = self.collection_stats['total_collections']
        self.collection_stats['average_collection_time'] = (
            (current_avg * (total_collections - 1) + collection_time) / total_collections
        )
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get the current status of the real-time monitoring system."""
        return {
            'status': 'operational',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'data_sources': len(self.data_sources),
            'last_collection': self.collection_stats['last_collection_time'],
            'collection_stats': self.collection_stats,
            'active_alerts': len([a for a in self.alert_history if a['severity'] in ['high', 'critical']]),
            'total_alerts': len(self.alert_history),
            'system_health': {
                'cpu_usage': psutil.cpu_percent(),
                'memory_usage': psutil.virtual_memory().percent,
                'disk_usage': psutil.disk_usage('/').percent
            }
        }
    
    async def cleanup(self):
        """Cleanup resources."""
        try:
            if self.session:
                await self.session.close()
            
            if self.redis_client:
                self.redis_client.close()
            
            self.executor.shutdown(wait=True)
            
            self.logger.info("RealTimeInfrastructureMonitor cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")

# Example usage
async def main():
    """Example usage of the real-time monitor."""
    monitor = RealTimeInfrastructureMonitor()
    
    try:
        # Initialize the monitor
        if await monitor.initialize():
            print("✅ Monitor initialized successfully")
            
            # Collect data
            data = await monitor.collect_all_data()
            print(f"📊 Data collected: {len(data)} sources")
            
            # Get system status
            status = await monitor.get_system_status()
            print(f"🔍 System status: {status['status']}")
            
            # Show some sample data
            if 'mumbai_traffic' in data:
                traffic_summary = data['mumbai_traffic'].get('summary', {})
                print(f"🚗 Traffic summary: {traffic_summary}")
            
            if 'mumbai_weather' in data:
                weather_data = data['mumbai_weather'].get('data', {})
                print(f"🌤️ Weather: {weather_data.get('temperature', 'N/A')}°C, {weather_data.get('weather_condition', 'N/A')}")
        
        else:
            print("❌ Monitor initialization failed")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        await monitor.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
