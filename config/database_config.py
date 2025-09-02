"""
Database Configuration for CNM Project
Supports multiple database types with SQLite as default for demo
"""

import os
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

class DatabaseType(Enum):
    """Supported database types."""
    SQLITE = "sqlite"
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"

@dataclass
class DatabaseConfig:
    """Database configuration settings."""
    
    # Database type - default to SQLite for demo
    database_type: DatabaseType = DatabaseType.SQLITE
    
    # SQLite configuration (default for demo)
    sqlite_path: str = "cnm_demo.db"
    
    # PostgreSQL configuration (for production)
    host: str = "localhost"
    port: int = 5432
    database: str = "cnm_db"
    username: str = "cnm_user"
    password: str = "cnm_password"
    
    # Connection pool settings
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    pool_recycle: int = 3600
    
    # SSL settings
    ssl_mode: str = "prefer"
    ssl_cert: Optional[str] = None
    ssl_key: Optional[str] = None
    ssl_ca: Optional[str] = None
    
    # Performance settings
    echo: bool = False
    echo_pool: bool = False
    
    def __post_init__(self):
        """Set default values based on environment."""
        # Check if we're in demo mode
        if os.getenv("CNM_DEMO_MODE", "true").lower() == "true":
            self.database_type = DatabaseType.SQLITE
            self.sqlite_path = "cnm_demo.db"
        
        # Override with environment variables if set
        if os.getenv("CNM_DB_TYPE"):
            try:
                self.database_type = DatabaseType(os.getenv("CNM_DB_TYPE"))
            except ValueError:
                pass
        
        if os.getenv("CNM_DB_HOST"):
            self.host = os.getenv("CNM_DB_HOST")
        if os.getenv("CNM_DB_PORT"):
            self.port = int(os.getenv("CNM_DB_PORT"))
        if os.getenv("CNM_DB_NAME"):
            self.database = os.getenv("CNM_DB_NAME")
        if os.getenv("CNM_DB_USER"):
            self.username = os.getenv("CNM_DB_USER")
        if os.getenv("CNM_DB_PASSWORD"):
            self.password = os.getenv("CNM_DB_PASSWORD")
    
    def get_connection_string(self) -> str:
        """Get database connection string."""
        if self.database_type == DatabaseType.SQLITE:
            return f"sqlite:///{self.sqlite_path}"
        elif self.database_type == DatabaseType.POSTGRESQL:
            return f"postgresql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
        elif self.database_type == DatabaseType.MYSQL:
            return f"mysql+pymysql://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"
        else:
            raise ValueError(f"Unsupported database type: {self.database_type}")
    
    def get_sqlalchemy_url(self) -> str:
        """Get SQLAlchemy URL for the database."""
        return self.get_connection_string()
    
    def is_sqlite(self) -> bool:
        """Check if using SQLite database."""
        return self.database_type == DatabaseType.SQLITE
    
    def is_production_ready(self) -> bool:
        """Check if configuration is production-ready."""
        return (
            self.database_type != DatabaseType.SQLITE and
            self.host != "localhost" and
            self.username != "cnm_user" and
            self.password != "cnm_password"
        )

# Default configuration for demo
DEMO_CONFIG = DatabaseConfig(
    database_type=DatabaseType.SQLITE,
    sqlite_path="cnm_demo.db",
    echo=True  # Show SQL queries for demo
)

# Production configuration template
PRODUCTION_CONFIG = DatabaseConfig(
    database_type=DatabaseType.POSTGRESQL,
    host="your-production-host",
    port=5432,
    database="cnm_production",
    username="your_username",
    password="your_secure_password",
    ssl_mode="require",
    echo=False
)

def get_database_config() -> DatabaseConfig:
    """Get database configuration based on environment."""
    if os.getenv("CNM_ENVIRONMENT") == "production":
        return PRODUCTION_CONFIG
    else:
        return DEMO_CONFIG
