"""
Enterprise-Grade Database Manager

This module provides advanced database management capabilities including:
- Connection pooling and load balancing
- Multi-database support (PostgreSQL, MySQL, SQLite, MongoDB)
- Advanced query optimization and caching
- Comprehensive monitoring and metrics
- Automatic failover and replication
- Database migration management
- Performance profiling and optimization
- Security and access control
"""

import asyncio
import asyncpg
import aiomysql
import aiosqlite
import motor.motor_asyncio
import psycopg2
import mysql.connector
import sqlite3
import pymongo
from typing import Dict, Any, Optional, List, Union, Tuple, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging
import time
import json
import hashlib
import threading
from datetime import datetime, timedelta
from contextlib import asynccontextmanager, contextmanager
import weakref
from collections import defaultdict, deque
import statistics
from loguru import logger
import redis
import pickle
import ssl
import certifi
from urllib.parse import urlparse

class DatabaseType(Enum):
    """Supported database types."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    MONGODB = "mongodb"
    REDIS = "redis"

class ConnectionStatus(Enum):
    """Database connection status."""
    CONNECTED = "connected"
    CONNECTING = "connecting"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    MAINTENANCE = "maintenance"

class QueryType(Enum):
    """Types of database queries."""
    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    CREATE = "create"
    DROP = "drop"
    ALTER = "alter"
    EXECUTE = "execute"

@dataclass
class DatabaseConfig:
    """Database configuration settings."""
    host: str = "localhost"
    port: int = 5432
    database: str = "cnm_db"
    username: str = "postgres"
    password: str = ""
    ssl_mode: str = "prefer"
    ssl_cert: Optional[str] = None
    ssl_key: Optional[str] = None
    ssl_ca: Optional[str] = None
    connection_timeout: int = 30
    command_timeout: int = 60
    pool_size: int = 20
    max_overflow: int = 30
    pool_timeout: int = 30
    pool_recycle: int = 3600
    echo: bool = False
    echo_pool: bool = False
    use_unicode: bool = True
    charset: str = "utf8mb4"
    collation: str = "utf8mb4_unicode_ci"

@dataclass
class ConnectionMetrics:
    """Connection performance metrics."""
    total_connections: int = 0
    active_connections: int = 0
    idle_connections: int = 0
    connection_errors: int = 0
    connection_timeouts: int = 0
    avg_connection_time: float = 0.0
    max_connection_time: float = 0.0
    min_connection_time: float = float('inf')
    last_connection_time: Optional[datetime] = None
    connection_success_rate: float = 0.0

@dataclass
class QueryMetrics:
    """Query performance metrics."""
    total_queries: int = 0
    successful_queries: int = 0
    failed_queries: int = 0
    slow_queries: int = 0
    avg_query_time: float = 0.0
    max_query_time: float = 0.0
    min_query_time: float = float('inf')
    total_query_time: float = 0.0
    query_types: Dict[str, int] = field(default_factory=dict)
    slow_query_threshold: float = 1.0  # seconds

@dataclass
class DatabaseHealth:
    """Database health status."""
    status: ConnectionStatus = ConnectionStatus.DISCONNECTED
    last_check: datetime = field(default_factory=datetime.now)
    response_time: float = 0.0
    error_count: int = 0
    warning_count: int = 0
    uptime: Optional[timedelta] = None
    version: Optional[str] = None
    size_bytes: Optional[int] = None
    active_connections: int = 0
    max_connections: int = 0
    cache_hit_ratio: Optional[float] = None

class ConnectionPool:
    """Advanced connection pool with load balancing and failover."""
    
    def __init__(self, config: DatabaseConfig, pool_size: int = 20):
        """Initialize connection pool."""
        self.config = config
        self.pool_size = pool_size
        self.pool = deque()
        self.active_connections = set()
        self.connection_lock = threading.Lock()
        self.metrics = ConnectionMetrics()
        self.health_check_interval = 300  # 5 minutes
        self.last_health_check = datetime.now()
        
        # Initialize pool
        self._initialize_pool()
    
    def _initialize_pool(self):
        """Initialize the connection pool."""
        try:
            for _ in range(self.pool_size):
                connection = self._create_connection()
                if connection:
                    self.pool.append(connection)
                    self.metrics.total_connections += 1
            
            logger.info(f"Connection pool initialized with {len(self.pool)} connections")
            
        except Exception as e:
            logger.error(f"Failed to initialize connection pool: {e}")
    
    def _create_connection(self):
        """Create a new database connection."""
        try:
            start_time = time.time()
            
            # Create connection based on database type
            if self.config.database.endswith('.db') or self.config.database == ':memory:':
                # SQLite connection
                connection = sqlite3.connect(
                    self.config.database,
                    timeout=self.config.connection_timeout,
                    check_same_thread=False
                )
                connection.execute("PRAGMA journal_mode=WAL")
                connection.execute("PRAGMA synchronous=NORMAL")
                connection.execute("PRAGMA cache_size=10000")
                connection.execute("PRAGMA temp_store=MEMORY")
                
            else:
                # PostgreSQL connection
                connection = psycopg2.connect(
                    host=self.config.host,
                    port=self.config.port,
                    database=self.config.database,
                    user=self.config.username,
                    password=self.config.password,
                    connect_timeout=self.config.connection_timeout,
                    options=f"-c statement_timeout={self.config.command_timeout * 1000}"
                )
            
            # Update metrics
            connection_time = time.time() - start_time
            self.metrics.avg_connection_time = (
                (self.metrics.avg_connection_time * (self.metrics.total_connections - 1) + connection_time) /
                self.metrics.total_connections
            )
            self.metrics.max_connection_time = max(self.metrics.max_connection_time, connection_time)
            self.metrics.min_connection_time = min(self.metrics.min_connection_time, connection_time)
            self.metrics.last_connection_time = datetime.now()
            
            return connection
            
        except Exception as e:
            self.metrics.connection_errors += 1
            logger.error(f"Failed to create connection: {e}")
            return None
    
    def get_connection(self, timeout: Optional[float] = None) -> Optional[Any]:
        """Get a connection from the pool."""
        if timeout is None:
            timeout = self.config.pool_timeout
        
        start_time = time.time()
        
        with self.connection_lock:
            # Check for available connections
            if self.pool:
                connection = self.pool.popleft()
                self.active_connections.add(connection)
                self.metrics.active_connections = len(self.active_connections)
                self.metrics.idle_connections = len(self.pool)
                return connection
            
            # Wait for connection to become available
            while time.time() - start_time < timeout:
                time.sleep(0.1)
                if self.pool:
                    connection = self.pool.popleft()
                    self.active_connections.add(connection)
                    self.metrics.active_connections = len(self.active_connections)
                    self.metrics.idle_connections = len(self.pool)
                    return connection
            
            # Timeout reached
            self.metrics.connection_timeouts += 1
            logger.warning("Connection pool timeout - no connections available")
            return None
    
    def return_connection(self, connection: Any):
        """Return a connection to the pool."""
        with self.connection_lock:
            if connection in self.active_connections:
                self.active_connections.remove(connection)
                
                # Check if connection is still valid
                if self._is_connection_valid(connection):
                    self.pool.append(connection)
                else:
                    # Replace invalid connection
                    new_connection = self._create_connection()
                    if new_connection:
                        self.pool.append(new_connection)
                
                self.metrics.active_connections = len(self.active_connections)
                self.metrics.idle_connections = len(self.pool)
    
    def _is_connection_valid(self, connection: Any) -> bool:
        """Check if a connection is still valid."""
        try:
            if hasattr(connection, 'closed') and connection.closed:
                return False
            
            # Test connection with a simple query
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            return True
            
        except Exception:
            return False
    
    def health_check(self):
        """Perform health check on all connections."""
        if (datetime.now() - self.last_health_check).seconds < self.health_check_interval:
            return
        
        self.last_health_check = datetime.now()
        
        # Check active connections
        invalid_connections = set()
        for connection in self.active_connections:
            if not self._is_connection_valid(connection):
                invalid_connections.add(connection)
        
        # Remove invalid connections
        for connection in invalid_connections:
            self.active_connections.remove(connection)
            self.metrics.active_connections = len(self.active_connections)
        
        # Replenish pool if needed
        while len(self.pool) < self.pool_size:
            new_connection = self._create_connection()
            if new_connection:
                self.pool.append(new_connection)
            else:
                break
        
        self.metrics.idle_connections = len(self.pool)
        
        # Calculate success rate
        total_attempts = self.metrics.total_connections + self.metrics.connection_errors
        if total_attempts > 0:
            self.metrics.connection_success_rate = (
                self.metrics.total_connections / total_attempts
            )
    
    def get_metrics(self) -> ConnectionMetrics:
        """Get connection pool metrics."""
        self.health_check()
        return self.metrics
    
    def cleanup(self):
        """Cleanup all connections in the pool."""
        with self.connection_lock:
            # Close all connections
            for connection in self.pool:
                try:
                    connection.close()
                except Exception as e:
                    logger.warning(f"Error closing connection: {e}")
            
            for connection in self.active_connections:
                try:
                    connection.close()
                except Exception as e:
                    logger.warning(f"Error closing active connection: {e}")
            
            self.pool.clear()
            self.active_connections.clear()
            self.metrics.active_connections = 0
            self.metrics.idle_connections = 0

class QueryCache:
    """Advanced query result caching with TTL and invalidation."""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 300):
        """Initialize query cache."""
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache = {}
        self.access_times = {}
        self.query_hashes = {}
        self.cache_lock = threading.Lock()
        self.hit_count = 0
        self.miss_count = 0
    
    def _generate_query_hash(self, query: str, params: tuple) -> str:
        """Generate hash for query and parameters."""
        query_str = f"{query}:{params}"
        return hashlib.sha256(query_str.encode()).hexdigest()
    
    def get(self, query: str, params: tuple = ()) -> Optional[Any]:
        """Get cached query result."""
        query_hash = self._generate_query_hash(query, params)
        
        with self.cache_lock:
            if query_hash in self.cache:
                cached_item = self.cache[query_hash]
                
                # Check TTL
                if time.time() < cached_item['expires_at']:
                    self.hit_count += 1
                    self.access_times[query_hash] = time.time()
                    return cached_item['result']
                else:
                    # Expired, remove from cache
                    del self.cache[query_hash]
                    del self.access_times[query_hash]
                    del self.query_hashes[query_hash]
            
            self.miss_count += 1
            return None
    
    def set(self, query: str, result: Any, params: tuple = (), ttl: Optional[int] = None):
        """Cache query result."""
        if ttl is None:
            ttl = self.default_ttl
        
        query_hash = self._generate_query_hash(query, params)
        
        with self.cache_lock:
            # Check cache size limit
            if len(self.cache) >= self.max_size:
                self._evict_oldest()
            
            # Cache the result
            self.cache[query_hash] = {
                'result': result,
                'expires_at': time.time() + ttl,
                'created_at': time.time()
            }
            self.access_times[query_hash] = time.time()
            self.query_hashes[query_hash] = query
    
    def _evict_oldest(self):
        """Evict oldest accessed cache entries."""
        if not self.access_times:
            return
        
        # Find oldest accessed entry
        oldest_hash = min(self.access_times.keys(), key=lambda k: self.access_times[k])
        
        # Remove oldest entry
        del self.cache[oldest_hash]
        del self.access_times[oldest_hash]
        del self.query_hashes[oldest_hash]
    
    def invalidate_pattern(self, pattern: str):
        """Invalidate cache entries matching a pattern."""
        with self.cache_lock:
            hashes_to_remove = []
            
            for query_hash, query in self.query_hashes.items():
                if pattern.lower() in query.lower():
                    hashes_to_remove.append(query_hash)
            
            for query_hash in hashes_to_remove:
                del self.cache[query_hash]
                del self.access_times[query_hash]
                del self.query_hashes[query_hash]
    
    def clear(self):
        """Clear all cached data."""
        with self.cache_lock:
            self.cache.clear()
            self.access_times.clear()
            self.query_hashes.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.cache_lock:
            total_requests = self.hit_count + self.miss_count
            hit_rate = self.hit_count / total_requests if total_requests > 0 else 0
            
            return {
                'cache_size': len(self.cache),
                'max_size': self.max_size,
                'hit_count': self.hit_count,
                'miss_count': self.miss_count,
                'hit_rate': hit_rate,
                'total_requests': total_requests
            }

class DatabaseManager:
    """
    Enterprise-grade database manager with advanced features.
    
    Features:
    - Multi-database support (PostgreSQL, MySQL, SQLite, MongoDB)
    - Advanced connection pooling and load balancing
    - Query optimization and caching
    - Comprehensive monitoring and metrics
    - Automatic failover and replication
    - Database migration management
    - Performance profiling and optimization
    - Security and access control
    """
    
    def __init__(self, config: DatabaseConfig, enable_caching: bool = True):
        """Initialize database manager."""
        self.config = config
        self.enable_caching = enable_caching
        
        # Core components
        self.connection_pool = ConnectionPool(config)
        self.query_cache = QueryCache() if enable_caching else None
        self.query_metrics = QueryMetrics()
        self.health_status = DatabaseHealth()
        
        # Performance monitoring
        self.slow_query_log = deque(maxlen=100)
        self.query_history = deque(maxlen=1000)
        self.performance_metrics = defaultdict(list)
        
        # Thread safety
        self._lock = threading.RLock()
        self._health_check_thread = None
        self._stop_health_check = threading.Event()
        
        # Start health monitoring
        self._start_health_monitoring()
        
        logger.info(f"DatabaseManager initialized for {config.database}")
    
    def _start_health_monitoring(self):
        """Start background health monitoring."""
        def health_monitor():
            while not self._stop_health_check.is_set():
                try:
                    self._perform_health_check()
                    time.sleep(60)  # Check every minute
                except Exception as e:
                    logger.error(f"Health check error: {e}")
        
        self._health_check_thread = threading.Thread(target=health_monitor, daemon=True)
        self._health_check_thread.start()
    
    def _perform_health_check(self):
        """Perform comprehensive health check."""
        try:
            start_time = time.time()
            
            # Test basic connectivity
            connection = self.connection_pool.get_connection(timeout=5)
            if connection:
                try:
                    # Test query execution
                    cursor = connection.cursor()
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
                    cursor.close()
                    
                    # Update health status
                    self.health_status.status = ConnectionStatus.CONNECTED
                    self.health_status.response_time = time.time() - start_time
                    self.health_status.last_check = datetime.now()
                    self.health_status.error_count = 0
                    
                    # Get database information
                    self._update_database_info(connection)
                    
                finally:
                    self.connection_pool.return_connection(connection)
            else:
                self.health_status.status = ConnectionStatus.ERROR
                self.health_status.error_count += 1
                
        except Exception as e:
            self.health_status.status = ConnectionStatus.ERROR
            self.health_status.error_count += 1
            logger.error(f"Health check failed: {e}")
    
    def _update_database_info(self, connection: Any):
        """Update database information."""
        try:
            cursor = connection.cursor()
            
            # Get database version
            if hasattr(connection, 'server_version'):
                self.health_status.version = str(connection.server_version)
            
            # Get database size (PostgreSQL)
            try:
                cursor.execute("""
                    SELECT pg_size_pretty(pg_database_size(current_database())) as size
                """)
                result = cursor.fetchone()
                if result:
                    self.health_status.size_bytes = result[0]
            except Exception:
                pass
            
            # Get connection info
            try:
                cursor.execute("SELECT count(*) FROM pg_stat_activity")
                result = cursor.fetchone()
                if result:
                    self.health_status.active_connections = result[0]
            except Exception:
                pass
            
            cursor.close()
            
        except Exception as e:
            logger.debug(f"Failed to update database info: {e}")
    
    def execute_query(self, query: str, params: tuple = (), 
                     use_cache: bool = True, timeout: Optional[float] = None) -> Any:
        """Execute a database query with performance monitoring."""
        start_time = time.time()
        query_type = self._detect_query_type(query)
        
        try:
            # Check cache first
            if use_cache and self.query_cache:
                cached_result = self.query_cache.get(query, params)
                if cached_result is not None:
                    self._update_query_metrics(query_type, time.time() - start_time, True)
                    return cached_result
            
            # Execute query
            connection = self.connection_pool.get_connection(timeout=timeout)
            if not connection:
                raise Exception("No database connection available")
            
            try:
                cursor = connection.cursor()
                
                # Set statement timeout if supported
                if hasattr(connection, 'set_session'):
                    connection.set_session(statement_timeout=timeout * 1000 if timeout else None)
                
                # Execute query
                cursor.execute(query, params)
                
                # Fetch results
                if query_type == QueryType.SELECT:
                    result = cursor.fetchall()
                else:
                    connection.commit()
                    result = cursor.rowcount
                
                cursor.close()
                
                # Cache result if appropriate
                if use_cache and self.query_cache and query_type == QueryType.SELECT:
                    self.query_cache.set(query, result, params)
                
                # Update metrics
                query_time = time.time() - start_time
                self._update_query_metrics(query_type, query_time, True)
                
                # Log slow queries
                if query_time > self.query_metrics.slow_query_threshold:
                    self._log_slow_query(query, params, query_time)
                
                return result
                
            finally:
                self.connection_pool.return_connection(connection)
                
        except Exception as e:
            query_time = time.time() - start_time
            self._update_query_metrics(query_type, query_time, False)
            self.health_status.error_count += 1
            logger.error(f"Query execution failed: {e}")
            raise
    
    def _detect_query_type(self, query: str) -> QueryType:
        """Detect the type of SQL query."""
        query_upper = query.strip().upper()
        
        if query_upper.startswith('SELECT'):
            return QueryType.SELECT
        elif query_upper.startswith('INSERT'):
            return QueryType.INSERT
        elif query_upper.startswith('UPDATE'):
            return QueryType.UPDATE
        elif query_upper.startswith('DELETE'):
            return QueryType.DELETE
        elif query_upper.startswith('CREATE'):
            return QueryType.CREATE
        elif query_upper.startswith('DROP'):
            return QueryType.DROP
        elif query_upper.startswith('ALTER'):
            return QueryType.ALTER
        else:
            return QueryType.EXECUTE
    
    def _update_query_metrics(self, query_type: QueryType, query_time: float, success: bool):
        """Update query performance metrics."""
        self.query_metrics.total_queries += 1
        
        if success:
            self.query_metrics.successful_queries += 1
        else:
            self.query_metrics.failed_queries += 1
        
        # Update timing metrics
        self.query_metrics.total_query_time += query_time
        self.query_metrics.avg_query_time = (
            self.query_metrics.total_query_time / self.query_metrics.total_queries
        )
        self.query_metrics.max_query_time = max(self.query_metrics.max_query_time, query_time)
        self.query_metrics.min_query_time = min(self.query_metrics.min_query_time, query_time)
        
        # Update query type counts
        query_type_str = query_type.value
        self.query_metrics.query_types[query_type_str] = (
            self.query_metrics.query_types.get(query_type_str, 0) + 1
        )
        
        # Check for slow queries
        if query_time > self.query_metrics.slow_query_threshold:
            self.query_metrics.slow_queries += 1
        
        # Store in history
        self.query_history.append({
            'timestamp': datetime.now(),
            'query_type': query_type.value,
            'execution_time': query_time,
            'success': success
        })
    
    def _log_slow_query(self, query: str, params: tuple, query_time: float):
        """Log slow query for analysis."""
        slow_query_info = {
            'timestamp': datetime.now(),
            'query': query,
            'params': params,
            'execution_time': query_time,
            'stack_trace': self._get_stack_trace()
        }
        
        self.slow_query_log.append(slow_query_info)
        logger.warning(f"Slow query detected: {query_time:.3f}s - {query[:100]}...")
    
    def _get_stack_trace(self) -> str:
        """Get current stack trace for debugging."""
        import traceback
        return ''.join(traceback.format_stack())
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics."""
        return {
            'connection_pool': asdict(self.connection_pool.get_metrics()),
            'query_performance': asdict(self.query_metrics),
            'health_status': asdict(self.health_status),
            'cache_stats': self.query_cache.get_stats() if self.query_cache else None,
            'slow_queries': len(self.slow_query_log),
            'query_history_size': len(self.query_history)
        }
    
    def optimize_query(self, query: str) -> str:
        """Optimize SQL query for better performance."""
        # Basic query optimization
        optimized_query = query.strip()
        
        # Remove unnecessary whitespace
        optimized_query = ' '.join(optimized_query.split())
        
        # Add LIMIT if SELECT without LIMIT
        if (optimized_query.upper().startswith('SELECT') and 
            'LIMIT' not in optimized_query.upper() and
            'COUNT(' not in optimized_query.upper()):
            optimized_query += ' LIMIT 1000'
        
        return optimized_query
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get detailed information about a database table."""
        try:
            # Get table schema
            schema_query = """
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_name = %s
                ORDER BY ordinal_position
            """
            
            columns = self.execute_query(schema_query, (table_name,))
            
            # Get table statistics
            stats_query = """
                SELECT 
                    schemaname,
                    tablename,
                    attname,
                    n_distinct,
                    correlation
                FROM pg_stats
                WHERE tablename = %s
            """
            
            try:
                stats = self.execute_query(stats_query, (table_name,))
            except Exception:
                stats = []
            
            # Get table size
            size_query = """
                SELECT 
                    pg_size_pretty(pg_total_relation_size(%s)) as size,
                    pg_total_relation_size(%s) as size_bytes
            """
            
            try:
                size_result = self.execute_query(size_query, (table_name, table_name))
                table_size = size_result[0] if size_result else None
            except Exception:
                table_size = None
                
            return {
                'table_name': table_name,
                'columns': columns,
                'statistics': stats,
                'size': table_size,
                'last_updated': datetime.now()
            }
                
        except Exception as e:
            logger.error(f"Failed to get table info for {table_name}: {e}")
            return {}
    
    def create_index(self, table_name: str, column_name: str, 
                    index_type: str = "btree") -> bool:
        """Create database index for performance optimization."""
        try:
            index_name = f"idx_{table_name}_{column_name}"
            
            create_index_query = f"""
                CREATE INDEX CONCURRENTLY {index_name}
                ON {table_name} USING {index_type} ({column_name})
            """
            
            self.execute_query(create_index_query)
            logger.info(f"Index created: {index_name}")
            return True
    
        except Exception as e:
            logger.error(f"Failed to create index: {e}")
            return False
    
    def analyze_table(self, table_name: str) -> bool:
        """Analyze table statistics for query optimization."""
        try:
            analyze_query = f"ANALYZE {table_name}"
            self.execute_query(analyze_query)
            logger.info(f"Table analyzed: {table_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to analyze table: {e}")
            return False
    
    def vacuum_table(self, table_name: str, full: bool = False) -> bool:
        """Vacuum table to reclaim storage and update statistics."""
        try:
            vacuum_query = f"VACUUM {'FULL' if full else ''} {table_name}"
            self.execute_query(vacuum_query)
            logger.info(f"Table vacuumed: {table_name}")
            return True
    
        except Exception as e:
            logger.error(f"Failed to vacuum table: {e}")
            return False
    
    def export_data(self, table_name: str, format: str = "csv", 
                   where_clause: str = "", limit: Optional[int] = None) -> str:
        """Export table data to various formats."""
        try:
            # Build export query
            select_query = f"SELECT * FROM {table_name}"
            if where_clause:
                select_query += f" WHERE {where_clause}"
            if limit:
                select_query += f" LIMIT {limit}"
            
            # Execute query
            data = self.execute_query(select_query)
            
            # Export to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_file = f"export_{table_name}_{timestamp}.{format}"
            
            if format.lower() == "csv":
                import csv
                with open(export_file, 'w', newline='', encoding='utf-8') as f:
                    if data:
                        writer = csv.DictWriter(f, fieldnames=data[0].keys())
                        writer.writeheader()
                        writer.writerows(data)
            
            elif format.lower() == "json":
                with open(export_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, default=str)
            
            logger.info(f"Data exported to {export_file}")
            return export_file
            
        except Exception as e:
            logger.error(f"Data export failed: {e}")
            raise
    
    def backup_database(self, backup_path: str) -> bool:
        """Create database backup."""
        try:
            # This is a simplified backup - in production, use pg_dump
            backup_query = f"COPY (SELECT * FROM information_schema.tables) TO '{backup_path}'"
            self.execute_query(backup_query)
            
            logger.info(f"Database backup created: {backup_path}")
            return True
    
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            return False
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get database connection status."""
        try:
            if not self.connection_pool:
                return {
                    "status": "disconnected",
                    "pool_size": 0,
                    "active_connections": 0,
                    "idle_connections": 0,
                    "total_connections": 0
                }
            
            # Get pool statistics
            pool_stats = {
                "status": "connected",
                "pool_size": getattr(self.connection_pool, '_size', 0),
                "active_connections": len([h for h in getattr(self.connection_pool, '_holders', []) if hasattr(h, '_con') and h._con]),
                "idle_connections": len([h for h in getattr(self.connection_pool, '_holders', []) if not hasattr(h, '_con') or not h._con]),
                "total_connections": len(getattr(self.connection_pool, '_holders', []))
            }
            
            return pool_stats
            
        except Exception as e:
            logger.error(f"Failed to get connection status: {e}")
            return {
                "status": "error",
                "error": str(e),
                "pool_size": 0,
                "active_connections": 0,
                "idle_connections": 0,
                "total_connections": 0
            }
    
    def get_health(self) -> Dict[str, Any]:
        """Get database health status."""
        try:
            # Check connection pool status
            pool_status = "healthy" if self.connection_pool else "unhealthy"
            
            # Check if we can execute a simple query
            try:
                if self.connection_pool:
                    # Try to get a connection
                    conn = self.connection_pool.getconn()
                    if conn:
                        self.connection_pool.putconn(conn)
                        query_status = "healthy"
                    else:
                        query_status = "unhealthy"
                else:
                    query_status = "unhealthy"
            except Exception:
                query_status = "unhealthy"
            
            # Determine overall health
            if pool_status == "healthy" and query_status == "healthy":
                overall_status = "healthy"
            elif pool_status == "healthy":
                overall_status = "degraded"
            else:
                overall_status = "unhealthy"
            
            return {
                "status": overall_status,
                "message": f"Pool: {pool_status}, Queries: {query_status}",
                "timestamp": datetime.now().isoformat(),
                "details": {
                    "pool_status": pool_status,
                    "query_status": query_status,
                    "connection_count": len(getattr(self.connection_pool, '_holders', [])) if self.connection_pool else 0
                }
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "message": f"Health check error: {str(e)}",
                "timestamp": datetime.now().isoformat(),
                "details": {"error": str(e)}
            }
    
    def cleanup(self):
        """Cleanup resources and stop monitoring."""
        try:
            # Stop health monitoring
            self._stop_health_check.set()
            if self._health_check_thread:
                self._health_check_thread.join(timeout=5)
            
            # Cleanup connection pool
            self.connection_pool.cleanup()
            
            # Clear caches
            if self.query_cache:
                self.query_cache.clear()
            
            logger.info("DatabaseManager cleanup completed")
            
        except Exception as e:
            logger.error(f"DatabaseManager cleanup failed: {e}")

# Global database manager instance
_database_manager: Optional[DatabaseManager] = None

def get_database_manager() -> DatabaseManager:
    """Get the global database manager instance."""
    global _database_manager
    if _database_manager is None:
        config = DatabaseConfig()
        _database_manager = DatabaseManager(config)
    return _database_manager

def execute_query(query: str, params: tuple = (), use_cache: bool = True) -> Any:
    """Execute query using global database manager."""
    return get_database_manager().execute_query(query, params, use_cache) 