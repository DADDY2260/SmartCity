"""
Data Collection Module

This module handles collection of data from multiple sources:
- Social media platforms (Twitter, Instagram, Reddit, Facebook, LinkedIn)
- Government portals and official complaint systems
- Citizen reporting apps and websites
- CCTV cameras and traffic monitoring systems
- Drone footage and aerial surveys
- Satellite imagery and geospatial data
- IoT sensors (traffic sensors, air quality monitors)
- News articles and local media reports
- Academic research and urban planning reports
- Weather data and environmental sensors
"""

from .social_media_collector import SocialMediaCollector
from .visual_data_collector import VisualDataCollector
from .satellite_data_collector import SatelliteDataCollector
from .government_data_collector import GovernmentDataCollector
from .sensor_data_collector import SensorDataCollector

__all__ = [
    "SocialMediaCollector",
    "VisualDataCollector", 
    "SatelliteDataCollector",
    "GovernmentDataCollector",
    "SensorDataCollector"
] 