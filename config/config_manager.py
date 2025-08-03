"""
Configuration Manager for CNM Project
Handles loading, validation, and management of all project configurations
"""

import json
import os
from typing import Dict, Any, Optional
from pathlib import Path
from loguru import logger
from pydantic import BaseModel, Field

class DatabaseConfig(BaseModel):
    """Database configuration settings"""
    host: str = Field(default="localhost", description="Database host")
    port: int = Field(default=5432, description="Database port")
    name: str = Field(default="cnm_db", description="Database name")
    user: str = Field(default="postgres", description="Database user")
    password: str = Field(default="", description="Database password")
    pool_size: int = Field(default=10, description="Connection pool size")

class APIConfig(BaseModel):
    """API configuration settings"""
    host: str = Field(default="0.0.0.0", description="API host")
    port: int = Field(default=8000, description="API port")
    debug: bool = Field(default=False, description="Debug mode")
    workers: int = Field(default=4, description="Number of workers")

class SocialMediaConfig(BaseModel):
    """Social media API configuration"""
    twitter_api_key: Optional[str] = None
    twitter_api_secret: Optional[str] = None
    twitter_access_token: Optional[str] = None
    twitter_access_token_secret: Optional[str] = None
    
    reddit_client_id: Optional[str] = None
    reddit_client_secret: Optional[str] = None
    reddit_user_agent: str = "CNM-InfrastructureMonitor/1.0"
    
    facebook_app_id: Optional[str] = None
    facebook_app_secret: Optional[str] = None
    
    linkedin_client_id: Optional[str] = None
    linkedin_client_secret: Optional[str] = None

class SatelliteConfig(BaseModel):
    """Satellite data configuration"""
    nasa_api_key: Optional[str] = None
    esa_api_key: Optional[str] = None
    max_requests_per_hour: int = Field(default=100, description="Rate limit")
    data_directory: str = Field(default="./data/satellite", description="Data storage path")

class GovernmentConfig(BaseModel):
    """Government data API configuration"""
    data_gov_api_key: Optional[str] = None
    open_data_endpoints: Dict[str, str] = Field(default_factory=dict)
    cache_duration: int = Field(default=3600, description="Cache duration in seconds")

class SensorConfig(BaseModel):
    """IoT sensor configuration"""
    mqtt_broker: str = Field(default="localhost", description="MQTT broker address")
    mqtt_port: int = Field(default=1883, description="MQTT broker port")
    sensor_types: list = Field(default=["traffic", "air_quality", "noise", "vibration"], 
                              description="Types of sensors to monitor")

class VisualConfig(BaseModel):
    """Visual data processing configuration"""
    camera_urls: list = Field(default=[], description="List of camera URLs")
    image_processing_interval: int = Field(default=300, description="Processing interval in seconds")
    storage_path: str = Field(default="./data/visual", description="Image storage path")

class Settings(BaseModel):
    """Main application settings"""
    project_name: str = "City Network Monitor"
    version: str = "1.0.0"
    environment: str = Field(default="development", description="Environment (dev/prod)")
    
    # Sub-configurations
    database: DatabaseConfig = DatabaseConfig()
    api: APIConfig = APIConfig()
    social_media: SocialMediaConfig = SocialMediaConfig()
    satellite: SatelliteConfig = SatelliteConfig()
    government: GovernmentConfig = GovernmentConfig()
    sensor: SensorConfig = SensorConfig()
    visual: VisualConfig = VisualConfig()

class ConfigManager:
    """
    Manages all configuration for the CNM project
    
    TODO: Implement the following features:
    1. Environment-specific configuration loading
    2. Configuration validation
    3. Hot-reload capability
    4. Secret management integration
    5. Configuration encryption for sensitive data
    """
    
    def __init__(self, config_path: str = "config/settings.json"):
        """
        Initialize configuration manager
        
        Args:
            config_path: Path to the main configuration file
        """
        self.config_path = Path(config_path)
        self.settings = None
        self._load_config()
    
    def _load_config(self):
        """Load configuration from file or create default"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    config_data = json.load(f)
                self.settings = Settings(**config_data)
                logger.info(f"Configuration loaded from {self.config_path}")
            else:
                self.settings = Settings()
                self._save_config()
                logger.info("Default configuration created")
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            self.settings = Settings()
    
    def _save_config(self):
        """Save current configuration to file"""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.settings.dict(), f, indent=2)
            logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """
        Get a specific setting value
        
        Args:
            key: Setting key (dot notation supported)
            default: Default value if key not found
            
        Returns:
            Setting value or default
        """
        # TODO: Implement dot notation support (e.g., "database.host")
        # TODO: Add type validation for settings
        # TODO: Add environment variable override support
        
        keys = key.split('.')
        value = self.settings
        
        try:
            for k in keys:
                value = getattr(value, k)
            return value
        except AttributeError:
            return default
    
    def update_setting(self, key: str, value: Any):
        """
        Update a setting value
        
        Args:
            key: Setting key
            value: New value
        """
        # TODO: Implement setting update with validation
        # TODO: Add configuration change logging
        # TODO: Implement configuration backup before changes
        
        logger.info(f"Updating setting: {key} = {value}")
        # Implementation here
    
    def reload_config(self):
        """Reload configuration from file"""
        # TODO: Implement hot-reload functionality
        # TODO: Add configuration change notifications
        # TODO: Implement configuration validation on reload
        
        logger.info("Reloading configuration...")
        self._load_config()
    
    def validate_config(self) -> bool:
        """
        Validate current configuration
        
        Returns:
            True if configuration is valid, False otherwise
        """
        # TODO: Implement comprehensive configuration validation
        # TODO: Check API key formats
        # TODO: Validate file paths exist
        # TODO: Check network connectivity for external services
        
        try:
            # Basic validation - check if required fields are present
            required_fields = [
                "database.host",
                "database.name",
                "api.host",
                "api.port"
            ]
            
            for field in required_fields:
                if self.get_setting(field) is None:
                    logger.error(f"Missing required configuration: {field}")
                    return False
            
            logger.info("Configuration validation passed")
            return True
            
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def get_social_media_config(self) -> Dict[str, Any]:
        """Get social media configuration as dictionary"""
        return self.settings.social_media.dict()
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration as dictionary"""
        return self.settings.database.dict()
    
    def get_api_config(self) -> Dict[str, Any]:
        """Get API configuration as dictionary"""
        return self.settings.api.dict() 