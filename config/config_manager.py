"""
Enterprise-Grade Configuration Manager

This module provides advanced configuration management capabilities including:
- Multi-environment configuration support
- Hot-reloading configuration changes
- Configuration validation and schema enforcement
- Secure credential management
- Configuration versioning and rollback
- Environment-specific overrides
- Configuration encryption for sensitive data
"""

import os
import json
import yaml
import toml
import configparser
from pathlib import Path
from typing import Dict, Any, Optional, Union, List, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging
from datetime import datetime, timedelta
import hashlib
import secrets
import base64
from cryptography.fernet import Fernet
import threading
import time
import asyncio
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import jsonschema
from loguru import logger
import redis
import pickle
from contextlib import contextmanager

class ConfigFormat(Enum):
    """Supported configuration file formats."""
    JSON = "json"
    YAML = "yaml"
    TOML = "toml"
    INI = "ini"
    ENV = "env"

class Environment(Enum):
    """Supported deployment environments."""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"
    DEMO = "demo"

class ConfigValidationLevel(Enum):
    """Configuration validation levels."""
    NONE = "none"
    BASIC = "basic"
    STRICT = "strict"
    ENTERPRISE = "enterprise"

@dataclass
class ConfigSchema:
    """Configuration schema definition for validation."""
    required_fields: List[str] = field(default_factory=list)
    optional_fields: List[str] = field(default_factory=list)
    field_types: Dict[str, type] = field(default_factory=dict)
    field_constraints: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    nested_schemas: Dict[str, 'ConfigSchema'] = field(default_factory=dict)
    custom_validators: Dict[str, Callable] = field(default_factory=dict)

@dataclass
class ConfigMetadata:
    """Metadata for configuration tracking."""
    version: str = "1.0.0"
    last_modified: datetime = field(default_factory=datetime.now)
    checksum: str = ""
    environment: Environment = Environment.DEVELOPMENT
    source_file: str = ""
    validation_status: str = "unknown"
    encryption_status: str = "unknown"

class ConfigEncryption:
    """Handles encryption/decryption of sensitive configuration data."""
    
    def __init__(self, encryption_key: Optional[str] = None):
        """Initialize encryption with optional key."""
        if encryption_key:
            self.key = base64.urlsafe_b64encode(hashlib.sha256(encryption_key.encode()).digest())
        else:
            self.key = Fernet.generate_key()
        
        self.cipher = Fernet(self.key)
        self.encrypted_fields = set()
    
    def encrypt_value(self, value: str) -> str:
        """Encrypt a configuration value."""
        try:
            encrypted = self.cipher.encrypt(value.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            logger.warning(f"Encryption failed: {e}")
            return value
    
    def decrypt_value(self, encrypted_value: str) -> str:
        """Decrypt a configuration value."""
        try:
            decoded = base64.urlsafe_b64decode(encrypted_value.encode())
            decrypted = self.cipher.decrypt(decoded)
            return decrypted.decode()
        except Exception as e:
            logger.warning(f"Decryption failed: {e}")
            return encrypted_value
    
    def is_encrypted(self, value: str) -> bool:
        """Check if a value appears to be encrypted."""
        try:
            base64.urlsafe_b64decode(value.encode())
            return True
        except Exception:
            return False

class ConfigValidator:
    """Handles configuration validation and schema enforcement."""
    
    def __init__(self, validation_level: ConfigValidationLevel = ConfigValidationLevel.ENTERPRISE):
        """Initialize validator with specified validation level."""
        self.validation_level = validation_level
        self.validation_errors = []
        self.validation_warnings = []
    
    def validate_config(self, config: Dict[str, Any], schema: ConfigSchema) -> bool:
        """Validate configuration against schema."""
        self.validation_errors.clear()
        self.validation_warnings.clear()
        
        try:
            # Basic field validation
            self._validate_required_fields(config, schema)
            self._validate_field_types(config, schema)
            self._validate_field_constraints(config, schema)
            
            # Nested schema validation
            self._validate_nested_schemas(config, schema)
            
            # Custom validation
            self._run_custom_validators(config, schema)
            
            # Enterprise-level validations
            if self.validation_level == ConfigValidationLevel.ENTERPRISE:
                self._validate_enterprise_requirements(config)
            
            return len(self.validation_errors) == 0
            
        except Exception as e:
            self.validation_errors.append(f"Validation failed: {e}")
            return False
    
    def _validate_required_fields(self, config: Dict[str, Any], schema: ConfigSchema):
        """Validate that all required fields are present."""
        for field_name in schema.required_fields:
            if field_name not in config:
                self.validation_errors.append(f"Required field '{field_name}' is missing")
    
    def _validate_field_types(self, config: Dict[str, Any], schema: ConfigSchema):
        """Validate field types match expected types."""
        for field_name, expected_type in schema.field_types.items():
            if field_name in config:
                if not isinstance(config[field_name], expected_type):
                    self.validation_errors.append(
                        f"Field '{field_name}' has type {type(config[field_name]).__name__}, "
                        f"expected {expected_type.__name__}"
                    )
    
    def _validate_field_constraints(self, config: Dict[str, Any], schema: ConfigSchema):
        """Validate field constraints."""
        for field_name, constraints in schema.field_constraints.items():
            if field_name in config:
                value = config[field_name]
                
                if 'min' in constraints and value < constraints['min']:
                    self.validation_errors.append(
                        f"Field '{field_name}' value {value} is below minimum {constraints['min']}"
                    )
                
                if 'max' in constraints and value > constraints['max']:
                    self.validation_errors.append(
                        f"Field '{field_name}' value {value} is above maximum {constraints['max']}"
                    )
                
                if 'pattern' in constraints:
                    import re
                    if not re.match(constraints['pattern'], str(value)):
                        self.validation_errors.append(
                            f"Field '{field_name}' value does not match pattern {constraints['pattern']}"
                        )
    
    def _validate_nested_schemas(self, config: Dict[str, Any], schema: ConfigSchema):
        """Validate nested configuration schemas."""
        for field_name, nested_schema in schema.nested_schemas.items():
            if field_name in config and isinstance(config[field_name], dict):
                if not self.validate_config(config[field_name], nested_schema):
                    self.validation_errors.extend([
                        f"Nested validation failed for '{field_name}': {error}"
                        for error in self.validation_errors
                    ])
    
    def _run_custom_validators(self, config: Dict[str, Any], schema: ConfigSchema):
        """Run custom validation functions."""
        for field_name, validator_func in schema.custom_validators.items():
            if field_name in config:
                try:
                    if not validator_func(config[field_name]):
                        self.validation_errors.append(f"Custom validation failed for field '{field_name}'")
                except Exception as e:
                    self.validation_errors.append(f"Custom validation error for field '{field_name}': {e}")
    
    def _validate_enterprise_requirements(self, config: Dict[str, Any]):
        """Enterprise-level validation requirements."""
        # Check for security-related configurations
        if 'security' in config:
            security_config = config['security']
            if 'encryption_enabled' in security_config and security_config['encryption_enabled']:
                if 'encryption_key' not in security_config:
                    self.validation_errors.append("Encryption enabled but no encryption key provided")
        
        # Check for logging configurations
        if 'logging' in config:
            logging_config = config['logging']
            required_logging_fields = ['level', 'format', 'output']
            for field in required_logging_fields:
                if field not in logging_config:
                    self.validation_errors.append(f"Required logging field '{field}' is missing")
    
    def get_validation_report(self) -> Dict[str, Any]:
        """Get comprehensive validation report."""
        return {
            "validation_level": self.validation_level.value,
            "is_valid": len(self.validation_errors) == 0,
            "errors": self.validation_errors,
            "warnings": self.validation_warnings,
            "error_count": len(self.validation_errors),
            "warning_count": len(self.validation_warnings),
            "timestamp": datetime.now().isoformat()
        }

class ConfigWatcher(FileSystemEventHandler):
    """Watches configuration files for changes and triggers reloads."""
    
    def __init__(self, config_manager: 'ConfigManager'):
        """Initialize watcher with config manager reference."""
        self.config_manager = config_manager
        self.last_modified = {}
        self.debounce_time = 1.0  # seconds
    
    def on_modified(self, event):
        """Handle file modification events."""
        if event.is_directory:
            return
        
        file_path = str(event.src_path)
        current_time = time.time()
        
        # Debounce rapid file changes
        if file_path in self.last_modified:
            if current_time - self.last_modified[file_path] < self.debounce_time:
                return
        
        self.last_modified[file_path] = current_time
        
        # Trigger configuration reload
        logger.info(f"Configuration file modified: {file_path}")
        asyncio.create_task(self.config_manager.reload_config())

class ConfigManager:
    """
    Enterprise-grade configuration manager with advanced features.
    
    Features:
    - Multi-format configuration support (JSON, YAML, TOML, INI, ENV)
    - Environment-specific configuration overrides
    - Hot-reloading configuration changes
    - Configuration validation and schema enforcement
    - Secure credential management with encryption
    - Configuration versioning and rollback
    - Redis-based configuration caching
    - Comprehensive logging and monitoring
    """
    
    def __init__(self, 
                 config_dir: str = "config",
                 environment: Environment = Environment.DEVELOPMENT,
                 validation_level: ConfigValidationLevel = ConfigValidationLevel.ENTERPRISE,
                 enable_watching: bool = True,
                 enable_encryption: bool = True,
                 enable_caching: bool = True):
        """Initialize the configuration manager."""
        self.config_dir = Path(config_dir)
        self.environment = environment
        self.validation_level = validation_level
        self.enable_watching = enable_watching
        self.enable_encryption = enable_encryption
        self.enable_caching = enable_caching
        
        # Core configuration storage
        self.config_data: Dict[str, Any] = {}
        self.config_metadata: Dict[str, ConfigMetadata] = {}
        self.config_schemas: Dict[str, ConfigSchema] = {}
        
        # Advanced features
        self.encryption = ConfigEncryption() if enable_encryption else None
        self.validator = ConfigValidator(validation_level)
        self.watcher = None
        self.observer = None
        
        # Caching
        self.redis_client = None
        self.cache_ttl = 3600  # 1 hour
        self._setup_caching()
        
        # Configuration history for rollback
        self.config_history: List[Dict[str, Any]] = []
        self.max_history_size = 10
        
        # Thread safety
        self._config_lock = threading.RLock()
        self._reload_callbacks: List[Callable] = []
        
        # Initialize configuration
        self._load_configuration()
        
        # Setup file watching if enabled
        if enable_watching:
            self._setup_file_watching()
        
        logger.info(f"ConfigManager initialized for {environment.value} environment")
    
    def _setup_caching(self):
        """Setup Redis caching if available."""
        if not self.enable_caching:
            return
        
        try:
            redis_host = os.getenv('REDIS_HOST', 'localhost')
            redis_port = int(os.getenv('REDIS_PORT', 6379))
            redis_db = int(os.getenv('REDIS_DB', 0))
            
            self.redis_client = redis.Redis(
                host=redis_host,
                port=redis_port,
                db=redis_db,
                decode_responses=False,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # Test connection
            self.redis_client.ping()
            logger.info("Redis caching enabled")
            
        except Exception as e:
            logger.warning(f"Redis caching disabled: {e}")
            self.redis_client = None
    
    def start_watching(self):
        """Start configuration file watching."""
        if self.enable_watching and hasattr(self, 'observer') and self.observer:
            try:
                if not self.observer.is_alive():
                    self.observer.start()
                    logger.info("Configuration file watching started")
            except Exception as e:
                logger.warning(f"Failed to start file watching: {e}")
    
    def stop_watching(self):
        """Stop configuration file watching."""
        if hasattr(self, 'observer') and self.observer:
            try:
                if self.observer.is_alive():
                    self.observer.stop()
                    self.observer.join()
                    logger.info("Configuration file watching stopped")
            except Exception as e:
                logger.warning(f"Failed to stop file watching: {e}")
    
    def _setup_file_watching(self):
        """Setup file system watching for configuration changes."""
        try:
            self.observer = Observer()
            self.watcher = ConfigWatcher(self)
            
            # Watch configuration directory
            self.observer.schedule(self.watcher, str(self.config_dir), recursive=True)
            self.observer.start()
            
            logger.info("Configuration file watching enabled")
            
        except Exception as e:
            logger.warning(f"File watching disabled: {e}")
            self.enable_watching = False
    
    def _load_configuration(self):
        """Load all configuration files."""
        try:
            # Ensure config directory exists
            self.config_dir.mkdir(exist_ok=True)
            
            # Load environment-specific configuration
            self._load_environment_config()
            
            # Load base configuration
            self._load_base_config()
            
            # Load additional configuration files
            self._load_additional_configs()
            
            # Validate configuration
            self._validate_all_configs()
            
            # Store in history
            self._store_config_history()
            
            logger.info("Configuration loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise
    
    def _load_environment_config(self):
        """Load environment-specific configuration."""
        env_config_file = self.config_dir / f"config.{self.environment.value}.{self._get_default_format()}"
        
        if env_config_file.exists():
            config_data = self._load_config_file(env_config_file)
            if config_data:
                self.config_data.update(config_data)
                self._update_metadata(env_config_file, "environment")
                logger.info(f"Loaded environment configuration: {env_config_file}")
    
    def _load_base_config(self):
        """Load base configuration file."""
        base_config_file = self.config_dir / f"config.{self._get_default_format()}"
        
        if base_config_file.exists():
            config_data = self._load_config_file(base_config_file)
            if config_data:
                self.config_data.update(config_data)
                self._update_metadata(base_config_file, "base")
                logger.info(f"Loaded base configuration: {base_config_file}")
    
    def _load_additional_configs(self):
        """Load additional configuration files."""
        config_patterns = [
            "*.json", "*.yaml", "*.yml", "*.toml", "*.ini", "*.env"
        ]
        
        for pattern in config_patterns:
            for config_file in self.config_dir.glob(pattern):
                if config_file.name.startswith("config."):
                    continue  # Skip main config files
                
                config_data = self._load_config_file(config_file)
                if config_data:
                    self.config_data.update(config_data)
                    self._update_metadata(config_file, "additional")
                    logger.info(f"Loaded additional configuration: {config_file}")
    
    def _load_config_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load configuration from a specific file."""
        try:
            file_format = self._detect_file_format(file_path)
            
            if file_format == ConfigFormat.JSON:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            
            elif file_format == ConfigFormat.YAML:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f)
            
            elif file_format == ConfigFormat.TOML:
                return toml.load(file_path)
            
            elif file_format == ConfigFormat.INI:
                config = configparser.ConfigParser()
                config.read(file_path)
                return self._ini_to_dict(config)
            
            elif file_format == ConfigFormat.ENV:
                return self._load_env_file(file_path)
            
            else:
                logger.warning(f"Unsupported file format: {file_path}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to load config file {file_path}: {e}")
            return None
    
    def _detect_file_format(self, file_path: Path) -> ConfigFormat:
        """Detect the format of a configuration file."""
        suffix = file_path.suffix.lower()
        
        if suffix == '.json':
            return ConfigFormat.JSON
        elif suffix in ['.yaml', '.yml']:
            return ConfigFormat.YAML
        elif suffix == '.toml':
            return ConfigFormat.TOML
        elif suffix == '.ini':
            return ConfigFormat.INI
        elif suffix == '.env':
            return ConfigFormat.ENV
        else:
            return ConfigFormat.JSON  # Default
    
    def _get_default_format(self) -> str:
        """Get the default configuration format."""
        return "yaml"
    
    def _ini_to_dict(self, config: configparser.ConfigParser) -> Dict[str, Any]:
        """Convert INI config to dictionary."""
        result = {}
        for section in config.sections():
            result[section] = dict(config.items(section))
        return result
    
    def _load_env_file(self, file_path: Path) -> Dict[str, Any]:
        """Load environment variables from .env file."""
        result = {}
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        result[key.strip()] = value.strip()
        except Exception as e:
            logger.error(f"Failed to load .env file: {e}")
        
        return result
    
    def _update_metadata(self, file_path: Path, config_type: str):
        """Update configuration metadata."""
        try:
            file_stat = file_path.stat()
            checksum = self._calculate_file_checksum(file_path)
            
            metadata = ConfigMetadata(
                version="1.0.0",
                last_modified=datetime.fromtimestamp(file_stat.st_mtime),
                checksum=checksum,
                environment=self.environment,
                source_file=str(file_path),
                validation_status="pending",
                encryption_status="pending"
            )
            
            self.config_metadata[config_type] = metadata
            
        except Exception as e:
            logger.warning(f"Failed to update metadata for {file_path}: {e}")
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of a file."""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        except Exception:
            return ""
    
    def validate_config(self) -> bool:
        """Validate the current configuration."""
        try:
            # Validate all loaded configurations
            self._validate_all_configs()
            
            # Check if any configurations are invalid
            invalid_configs = [
                config_type for config_type, metadata in self.config_metadata.items()
                if metadata.validation_status == "invalid"
            ]
            
            if invalid_configs:
                logger.warning(f"Invalid configurations found: {invalid_configs}")
                return False
            
            logger.info("Configuration validation completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def _validate_all_configs(self):
        """Validate all loaded configurations."""
        for config_type, metadata in self.config_metadata.items():
            try:
                # Get schema for this config type
                schema = self.config_schemas.get(config_type, self._get_default_schema())
                
                # Validate configuration
                is_valid = self.validator.validate_config(self.config_data, schema)
                
                # Update validation status
                metadata.validation_status = "valid" if is_valid else "invalid"
                
                if not is_valid:
                    logger.warning(f"Configuration validation failed for {config_type}")
                    validation_report = self.validator.get_validation_report()
                    logger.warning(f"Validation report: {validation_report}")
                
            except Exception as e:
                logger.error(f"Validation error for {config_type}: {e}")
                metadata.validation_status = "error"
    
    def _get_default_schema(self) -> ConfigSchema:
        """Get default configuration schema."""
        return ConfigSchema(
            required_fields=[],
            optional_fields=[],
            field_types={},
            field_constraints={},
            nested_schemas={},
            custom_validators={}
        )
    
    def _store_config_history(self):
        """Store configuration in history for rollback capability."""
        config_snapshot = {
            "timestamp": datetime.now(),
            "config_data": self.config_data.copy(),
            "metadata": {k: asdict(v) for k, v in self.config_metadata.items()},
            "checksum": self._calculate_config_checksum()
        }
        
        self.config_history.append(config_snapshot)
        
        # Maintain history size limit
        if len(self.config_history) > self.max_history_size:
            self.config_history.pop(0)
    
    def _calculate_config_checksum(self) -> str:
        """Calculate checksum of current configuration."""
        config_str = json.dumps(self.config_data, sort_keys=True)
        return hashlib.sha256(config_str.encode()).hexdigest()
    
    def get(self, key: str, default: Any = None, decrypt: bool = True) -> Any:
        """Get configuration value by key."""
        try:
            with self._config_lock:
                # Check cache first
                if self.enable_caching and self.redis_client:
                    cached_value = self._get_from_cache(key)
                    if cached_value is not None:
                        return cached_value
                
                # Get from configuration
                value = self._get_nested_value(self.config_data, key, default)
                
                # Decrypt if needed
                if decrypt and self.encryption and isinstance(value, str):
                    if self.encryption.is_encrypted(value):
                        value = self.encryption.decrypt_value(value)
                
                # Cache the value
                if self.enable_caching and self.redis_client:
                    self._cache_value(key, value)
                
                return value
                
        except Exception as e:
            logger.error(f"Failed to get config value for key '{key}': {e}")
            return default
    
    def _get_nested_value(self, data: Dict[str, Any], key: str, default: Any) -> Any:
        """Get nested configuration value using dot notation."""
        keys = key.split('.')
        current = data
        
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return default
        
        return current
    
    def set(self, key: str, value: Any, encrypt: bool = False, persist: bool = True):
        """Set configuration value by key."""
        try:
            with self._config_lock:
                # Encrypt if needed
                if encrypt and self.encryption and isinstance(value, str):
                    value = self.encryption.encrypt_value(value)
                
                # Set nested value
                self._set_nested_value(self.config_data, key, value)
                
                # Update cache
                if self.enable_caching and self.redis_client:
                    self._cache_value(key, value)
                
                # Persist to file if requested
                if persist:
                    self._persist_configuration()
                
                # Trigger reload callbacks
                self._trigger_reload_callbacks()
                
                logger.info(f"Configuration value set: {key}")
                
        except Exception as e:
            logger.error(f"Failed to set config value for key '{key}': {e}")
            raise
    
    def _set_nested_value(self, data: Dict[str, Any], key: str, value: Any):
        """Set nested configuration value using dot notation."""
        keys = key.split('.')
        current = data
        
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        current[keys[-1]] = value
    
    def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get value from Redis cache."""
        try:
            cached_data = self.redis_client.get(f"config:{key}")
            if cached_data:
                return pickle.loads(cached_data)
        except Exception as e:
            logger.debug(f"Cache retrieval failed for key '{key}': {e}")
        
        return None
    
    def _cache_value(self, key: str, value: Any):
        """Cache value in Redis."""
        try:
            serialized_value = pickle.dumps(value)
            self.redis_client.setex(
                f"config:{key}",
                self.cache_ttl,
                serialized_value
            )
        except Exception as e:
            logger.debug(f"Cache storage failed for key '{key}': {e}")
    
    def _persist_configuration(self):
        """Persist configuration to file."""
        try:
            config_file = self.config_dir / f"config.{self._get_default_format()}"
            
            if self._get_default_format() == "yaml":
                with open(config_file, 'w', encoding='utf-8') as f:
                    yaml.dump(self.config_data, f, default_flow_style=False, indent=2)
            else:
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(self.config_data, f, indent=2, default=str)
            
            logger.info(f"Configuration persisted to {config_file}")
            
        except Exception as e:
            logger.error(f"Failed to persist configuration: {e}")
    
    def add_reload_callback(self, callback: Callable):
        """Add callback function to be called when configuration reloads."""
        self._reload_callbacks.append(callback)
        logger.info("Reload callback added")
    
    def _trigger_reload_callbacks(self):
        """Trigger all reload callback functions."""
        for callback in self._reload_callbacks:
            try:
                callback()
            except Exception as e:
                logger.error(f"Reload callback failed: {e}")
    
    async def reload_config(self):
        """Reload configuration from files."""
        try:
            logger.info("Reloading configuration...")
            
            # Store current config in history
            self._store_config_history()
            
            # Clear cache
            if self.enable_caching and self.redis_client:
                self._clear_cache()
            
            # Reload configuration
            self._load_configuration()
            
            # Trigger callbacks
            self._trigger_reload_callbacks()
            
            logger.info("Configuration reloaded successfully")
            
        except Exception as e:
            logger.error(f"Configuration reload failed: {e}")
            raise
    
    def _clear_cache(self):
        """Clear Redis cache."""
        try:
            if self.redis_client:
                # Clear all config-related keys
                for key in self.redis_client.scan_iter(match="config:*"):
                    self.redis_client.delete(key)
                logger.info("Configuration cache cleared")
        except Exception as e:
            logger.warning(f"Failed to clear cache: {e}")
    
    def rollback_config(self, steps: int = 1) -> bool:
        """Rollback configuration to previous version."""
        try:
            if len(self.config_history) < steps + 1:
                logger.warning(f"Cannot rollback {steps} steps, only {len(self.config_history)} available")
                return False
            
            # Get previous configuration
            previous_config = self.config_history[-(steps + 1)]
            
            # Restore configuration
            self.config_data = previous_config["config_data"].copy()
            self.config_metadata = {
                k: ConfigMetadata(**v) for k, v in previous_config["metadata"].items()
            }
            
            # Clear cache
            if self.enable_caching and self.redis_client:
                self._clear_cache()
            
            # Trigger callbacks
            self._trigger_reload_callbacks()
            
            logger.info(f"Configuration rolled back {steps} steps")
            return True
            
        except Exception as e:
            logger.error(f"Configuration rollback failed: {e}")
            return False
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get comprehensive configuration summary."""
        try:
            with self._config_lock:
                return {
                    "environment": self.environment.value,
                    "validation_level": self.validation_level.value,
                    "config_files": len(self.config_metadata),
                    "total_keys": self._count_config_keys(),
                    "encryption_enabled": self.enable_encryption,
                    "caching_enabled": self.enable_caching,
                    "file_watching_enabled": self.enable_watching,
                    "validation_status": self._get_overall_validation_status(),
                    "last_reload": self._get_last_reload_time(),
                    "history_size": len(self.config_history),
                    "cache_status": self._get_cache_status()
                }
        except Exception as e:
            logger.error(f"Failed to get config summary: {e}")
            return {}
    
    def get_environment(self) -> str:
        """Get current environment name."""
        return self.environment.value
    
    def get_config(self, key: str = None, default: Any = None) -> Any:
        """Get configuration value or entire config."""
        try:
            with self._config_lock:
                if key is None:
                    return self.config_data.copy()
                else:
                    return self.config_data.get(key, default)
        except Exception as e:
            logger.error(f"Failed to get config: {e}")
            return default
    
    def _count_config_keys(self) -> int:
        """Count total configuration keys."""
        def count_keys(data):
            if isinstance(data, dict):
                return sum(1 + count_keys(v) for v in data.values())
            return 0
        
        return count_keys(self.config_data)
    
    def _get_overall_validation_status(self) -> str:
        """Get overall validation status."""
        statuses = [meta.validation_status for meta in self.config_metadata.values()]
        
        if "invalid" in statuses:
            return "invalid"
        elif "error" in statuses:
            return "error"
        elif "pending" in statuses:
            return "pending"
        else:
            return "valid"
    
    def _get_last_reload_time(self) -> Optional[str]:
        """Get last reload time."""
        if self.config_history:
            return self.config_history[-1]["timestamp"].isoformat()
        return None
    
    def _get_cache_status(self) -> Dict[str, Any]:
        """Get cache status information."""
        if not self.enable_caching or not self.redis_client:
            return {"enabled": False}
        
        try:
            # Get cache statistics
            info = self.redis_client.info()
            return {
                "enabled": True,
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0)
            }
        except Exception:
            return {"enabled": True, "status": "unknown"}
    
    def export_config(self, format: ConfigFormat = ConfigFormat.JSON, 
                     include_metadata: bool = True) -> str:
        """Export configuration to specified format."""
        try:
            export_data = {"configuration": self.config_data}
            
            if include_metadata:
                export_data["metadata"] = {
                    k: asdict(v) for k, v in self.config_metadata.items()
                }
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_file = self.config_dir / f"config_export_{timestamp}.{format.value}"
            
            if format == ConfigFormat.JSON:
                with open(export_file, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, default=str)
            
            elif format == ConfigFormat.YAML:
                with open(export_file, 'w', encoding='utf-8') as f:
                    yaml.dump(export_data, f, default_flow_style=False, indent=2)
            
            elif format == ConfigFormat.TOML:
                with open(export_file, 'w', encoding='utf-8') as f:
                    toml.dump(export_data, export_file)
            
            logger.info(f"Configuration exported to {export_file}")
            return str(export_file)
            
        except Exception as e:
            logger.error(f"Configuration export failed: {e}")
            raise
    
    def cleanup(self):
        """Cleanup resources and stop file watching."""
        try:
            if self.observer:
                self.observer.stop()
                self.observer.join()
                logger.info("Configuration file watching stopped")
            
            if self.redis_client:
                self.redis_client.close()
                logger.info("Redis connection closed")
                
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")

# Global configuration manager instance
_config_manager: Optional[ConfigManager] = None

def get_config_manager() -> ConfigManager:
    """Get the global configuration manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager

def get_config(key: str, default: Any = None) -> Any:
    """Get configuration value using global config manager."""
    return get_config_manager().get(key, default)

def set_config(key: str, value: Any, encrypt: bool = False):
    """Set configuration value using global config manager."""
    get_config_manager().set(key, value, encrypt) 