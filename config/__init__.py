"""
Configuration package for CNM (City Network Monitor)
Contains all configuration files and settings for the project
"""

from .config_manager import ConfigManager
from .settings import EnvironmentSettings as Settings

__all__ = ['ConfigManager', 'Settings'] 