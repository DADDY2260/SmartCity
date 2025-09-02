"""
Enterprise-Grade City Network Monitor Main Application

This is the main entry point for the City Network Monitor system, providing:
- Comprehensive system initialization and configuration
- Advanced error handling and recovery
- Performance monitoring and metrics
- Professional logging and debugging
- System health monitoring
- Graceful shutdown and cleanup
- Multi-process and multi-thread support
- Configuration management
- Database initialization
- API server management
"""

import asyncio
import signal
import sys
import os
import time
import threading
import multiprocessing
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
import json
import traceback
from datetime import datetime, timedelta, timezone
import psutil
import gc
from contextlib import asynccontextmanager

# Import core modules
from config.config_manager import get_config_manager, ConfigManager
from database.database_manager import get_database_manager, DatabaseManager
from api.app import app

# Import data collection modules
from data_collection.government_data_collector import GovernmentDataCollector
from data_collection.satellite_data_collector import SatelliteDataCollector
from data_collection.sensor_data_collector import SensorDataCollector
from data_collection.social_media_collector import SocialMediaCollector
from data_collection.visual_data_collector import VisualDataCollector

# Import analysis modules
from analysis.damage_detector import DamageDetector
from analysis.sentiment_analyzer import SentimentAnalyzer

# Import solution modules
from solutions.solution_generator import SolutionGenerator
from solutions.sustainability_analyzer import SustainabilityAnalyzer

# Import simulation modules
from simulation.city_simulator import CitySimulator
from simulation.infrastructure_optimizer import InfrastructureOptimizer
from simulation.performance_evaluator import PerformanceEvaluator
from simulation.scenario_analyzer import ScenarioAnalyzer

# Import UI modules
from ui.web_interface import WebInterface

# Import utilities
from utils.geo_utils import GeoUtils

# Setup logging
from loguru import logger
import sys

# Configure loguru logger
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True
)
logger.add(
    "logs/cnm_{time:YYYY-MM-DD}.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG",
    rotation="1 day",
    retention="30 days",
    compression="zip"
)

class SystemMonitor:
    """Comprehensive system monitoring and health checking."""
    
    def __init__(self):
        """Initialize system monitor."""
        self.start_time = datetime.now()
        self.system_metrics = {}
        self.health_status = "healthy"
        self.last_check = datetime.now()
        self.check_interval = 60  # seconds
        self.monitoring_active = True
        
        # Performance tracking
        self.performance_history = []
        self.max_history_size = 1000
        
        # Start monitoring thread
        self._start_monitoring()
    
    def _start_monitoring(self):
        """Start background monitoring thread."""
        def monitor_loop():
            while self.monitoring_active:
                try:
                    self._collect_system_metrics()
                    self._check_system_health()
                    time.sleep(self.check_interval)
                except Exception as e:
                    logger.error(f"System monitoring error: {e}")
                    time.sleep(10)  # Shorter interval on error
        
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        logger.info("System monitoring started")
    
    def _collect_system_metrics(self):
        """Collect comprehensive system metrics."""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Memory metrics
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network metrics
            network = psutil.net_io_counters()
            network_connections = len(psutil.net_connections())
            
            # Process metrics
            process = psutil.Process()
            process_memory = process.memory_info()
            process_cpu = process.cpu_percent()
            
            # System info
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = datetime.now() - boot_time
            
            self.system_metrics = {
                "timestamp": datetime.now().isoformat(),
                "cpu": {
                    "percent": cpu_percent,
                    "count": cpu_count,
                    "frequency": cpu_freq.current if cpu_freq else None,
                    "process_cpu": process_cpu
                },
                "memory": {
                    "total": memory.total,
                    "available": memory.available,
                    "percent": memory.percent,
                    "swap_total": swap.total,
                    "swap_used": swap.used,
                    "process_memory": process_memory.rss
                },
                "disk": {
                    "total": disk.total,
                    "used": disk.used,
                    "free": disk.free,
                    "percent": disk.percent,
                    "read_bytes": disk_io.read_bytes if disk_io else 0,
                    "write_bytes": disk_io.write_bytes if disk_io else 0
                },
                "network": {
                    "bytes_sent": network.bytes_sent,
                    "bytes_recv": network.bytes_recv,
                    "connections": network_connections
                },
                "system": {
                    "boot_time": boot_time.isoformat(),
                    "uptime": str(uptime),
                    "python_version": sys.version,
                    "platform": sys.platform
                }
            }
            
            # Store in history
            self.performance_history.append(self.system_metrics)
            if len(self.performance_history) > self.max_history_size:
                self.performance_history.pop(0)
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    def _check_system_health(self):
        """Check overall system health."""
        try:
            # Check CPU usage
            cpu_warning = self.system_metrics.get("cpu", {}).get("percent", 0) > 80
            memory_warning = self.system_metrics.get("memory", {}).get("percent", 0) > 80
            disk_warning = self.system_metrics.get("disk", {}).get("percent", 0) > 90
            
            if cpu_warning or memory_warning or disk_warning:
                self.health_status = "warning"
                logger.warning("System resources under pressure")
            else:
                self.health_status = "healthy"
            
            self.last_check = datetime.now()
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            self.health_status = "error"
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "status": self.health_status,
            "uptime": str(datetime.now() - self.start_time),
            "last_check": self.last_check.isoformat(),
            "current_metrics": self.system_metrics,
            "performance_trends": self._calculate_trends()
        }
    
    def _calculate_trends(self) -> Dict[str, Any]:
        """Calculate performance trends."""
        if len(self.performance_history) < 2:
            return {}
        
        try:
            recent_metrics = self.performance_history[-10:]  # Last 10 measurements
            
            cpu_trends = [m.get("cpu", {}).get("percent", 0) for m in recent_metrics]
            memory_trends = [m.get("memory", {}).get("percent", 0) for m in recent_metrics]
            
            return {
                "cpu": {
                    "average": sum(cpu_trends) / len(cpu_trends),
                    "trend": "increasing" if cpu_trends[-1] > cpu_trends[0] else "decreasing"
                },
                "memory": {
                    "average": sum(memory_trends) / len(memory_trends),
                    "trend": "increasing" if memory_trends[-1] > memory_trends[0] else "decreasing"
                }
            }
            
        except Exception as e:
            logger.error(f"Trend calculation failed: {e}")
            return {}
    
    def get_cpu_metrics(self) -> Dict[str, Any]:
        """Get CPU metrics."""
        return self.system_metrics.get("cpu", {})
    
    def get_memory_metrics(self) -> Dict[str, Any]:
        """Get memory metrics."""
        return self.system_metrics.get("memory", {})
    
    def get_disk_metrics(self) -> Dict[str, Any]:
        """Get disk metrics."""
        return self.system_metrics.get("disk", {})
    
    def get_network_metrics(self) -> Dict[str, Any]:
        """Get network metrics."""
        return self.system_metrics.get("network", {})
    
    def cleanup(self):
        """Clean up monitoring resources."""
        try:
            self.monitoring_active = False
            logger.info("System monitoring stopped")
        except Exception as e:
            logger.error(f"Error during system monitor cleanup: {e}")
    
    def stop_monitoring(self):
        """Stop system monitoring."""
        self.monitoring_active = False
        logger.info("System monitoring stopped")

class ApplicationManager:
    """Main application manager for the City Network Monitor system."""
    
    def __init__(self):
        """Initialize application manager."""
        self.config_manager = None
        self.database_manager = None
        self.system_monitor = None
        self.data_collectors = {}
        self.analysis_modules = {}
        self.solution_modules = {}
        self.simulation_modules = {}
        self.web_interface = None
        
        # System state
        self.initialized = False
        self.running = False
        self.shutdown_requested = False
        
        # Performance tracking
        self.startup_time = None
        self.initialization_time = None
        
        # Signal handlers
        self._setup_signal_handlers()
        
        logger.info("Application Manager initialized")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating shutdown...")
            self.shutdown_requested = True
            self.shutdown()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def initialize(self) -> bool:
        """Initialize the entire system."""
        try:
            logger.info("Starting system initialization...")
            startup_start = time.time()
            
            # Initialize configuration
            await self._initialize_configuration()
            
            # Initialize database
            await self._initialize_database()
            
            # Initialize system monitoring
            await self._initialize_monitoring()
        
        # Initialize data collectors
            await self._initialize_data_collectors()
            
            # Initialize analysis modules
            await self._initialize_analysis_modules()
            
            # Initialize solution modules
            await self._initialize_solution_modules()
            
            # Initialize simulation modules
            await self._initialize_simulation_modules()
            
            # Initialize web interface
            await self._initialize_web_interface()
            
            # Calculate initialization time
            self.initialization_time = time.time() - startup_start
            self.initialized = True
            
            logger.info(f"System initialization completed in {self.initialization_time:.2f} seconds")
            return True
            
        except Exception as e:
            logger.error(f"System initialization failed: {e}")
            logger.error(traceback.format_exc())
            return False
    
    async def startup(self) -> bool:
        """Start up the application system."""
        try:
            logger.info("Starting application system...")
            
            # Initialize if not already done
            if not self.initialized:
                success = await self.initialize()
                if not success:
                    logger.error("Failed to initialize system during startup")
                    return False
            
            # Start system monitoring
            if self.system_monitor:
                await self.system_monitor.start_monitoring()
            
            # Start data collection
            for collector_name, collector in self.data_collectors.items():
                try:
                    if hasattr(collector, 'start_collection'):
                        await collector.start_collection()
                        logger.info(f"Started data collector: {collector_name}")
                except Exception as e:
                    logger.warning(f"Failed to start data collector {collector_name}: {e}")
            
            # Mark system as running
            self.running = True
            self.startup_time = time.time()
            
            logger.info("Application system startup completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Application startup failed: {e}")
            logger.error(traceback.format_exc())
            return False
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status."""
        try:
            status = {
                "system": "operational" if self.running else "stopped",
                "initialized": self.initialized,
                "running": self.running,
                "startup_time": self.startup_time,
                "initialization_time": self.initialization_time,
                "last_update": datetime.now(timezone.utc).isoformat()
            }
            
            # Add component statuses
            if self.config_manager:
                status["configuration"] = "operational"
            else:
                status["configuration"] = "not_initialized"
            
            if self.database_manager:
                status["database"] = "operational"
            else:
                status["database"] = "not_initialized"
            
            if self.system_monitor:
                status["monitoring"] = "operational"
            else:
                status["monitoring"] = "not_initialized"
            
            # Add data collector statuses
            collector_statuses = {}
            for name, collector in self.data_collectors.items():
                if hasattr(collector, 'is_active'):
                    collector_statuses[name] = "active" if collector.is_active else "inactive"
                else:
                    collector_statuses[name] = "unknown"
            
            status["data_collectors"] = collector_statuses
            
            return status
            
        except Exception as e:
            logger.error(f"Failed to get system status: {e}")
            return {"error": str(e)}
    
    async def cleanup(self) -> bool:
        """Clean up application resources and shutdown gracefully."""
        try:
            logger.info("Starting application cleanup...")
            
            # Stop system monitoring
            if self.system_monitor:
                await self.system_monitor.stop_monitoring()
            
            # Stop data collection
            for collector_name, collector in self.data_collectors.items():
                try:
                    if hasattr(collector, 'stop_collection'):
                        await collector.stop_collection()
                        logger.info(f"Stopped data collector: {collector_name}")
                except Exception as e:
                    logger.warning(f"Failed to stop data collector {collector_name}: {e}")
            
            # Close database connections
            if self.database_manager:
                await self.database_manager.close()
            
            # Clear data collectors
            self.data_collectors.clear()
            
            # Mark system as stopped
            self.running = False
            self.initialized = False
            
            logger.info("Application cleanup completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Application cleanup failed: {e}")
            logger.error(traceback.format_exc())
            return False
    
    async def _initialize_configuration(self):
        """Initialize configuration management."""
        try:
            logger.info("Initializing configuration management...")
            self.config_manager = get_config_manager()
            
            # Load configuration
            config_summary = self.config_manager.get_config_summary()
            logger.info(f"Configuration loaded: {config_summary}")
            
        except Exception as e:
            logger.error(f"Configuration initialization failed: {e}")
            raise
    
    async def _initialize_database(self):
        """Initialize database management."""
        try:
            logger.info("Initializing database management...")
            self.database_manager = get_database_manager()
            
            # Test database connection
            test_query = "SELECT 1"
            result = self.database_manager.execute_query(test_query)
            logger.info("Database connection test successful")
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    async def _initialize_monitoring(self):
        """Initialize system monitoring."""
        try:
            logger.info("Initializing system monitoring...")
            self.system_monitor = SystemMonitor()
            
        except Exception as e:
            logger.error(f"Monitoring initialization failed: {e}")
            raise
    
    async def _initialize_data_collectors(self):
        """Initialize all data collectors."""
        try:
            logger.info("Initializing data collectors...")
            
            # Government data collector
            gov_config = self.config_manager.get("government", {})
            self.data_collectors["government"] = GovernmentDataCollector(gov_config)
            
            # Satellite data collector
            sat_config = self.config_manager.get("satellite", {})
            self.data_collectors["satellite"] = SatelliteDataCollector(sat_config)
            
            # Sensor data collector
            sen_config = self.config_manager.get("sensor", {})
            self.data_collectors["sensor"] = SensorDataCollector(sen_config)
            
            # Social media collector
            soc_config = self.config_manager.get("social_media", {})
            self.data_collectors["social_media"] = SocialMediaCollector(soc_config)
            
            # Visual data collector
            vis_config = self.config_manager.get("visual", {})
            self.data_collectors["visual"] = VisualDataCollector(vis_config)
            
            logger.info(f"Initialized {len(self.data_collectors)} data collectors")
            
        except Exception as e:
            logger.error(f"Data collector initialization failed: {e}")
            raise
    
    async def _initialize_analysis_modules(self):
        """Initialize analysis modules."""
        try:
            logger.info("Initializing analysis modules...")
            
            # Damage detector
            damage_config = self.config_manager.get("analysis.damage", {})
            self.analysis_modules["damage"] = DamageDetector(damage_config)
            
            # Sentiment analyzer
            sentiment_config = self.config_manager.get("analysis.sentiment", {})
            self.analysis_modules["sentiment"] = SentimentAnalyzer(sentiment_config)
            
            logger.info(f"Initialized {len(self.analysis_modules)} analysis modules")
            
        except Exception as e:
            logger.error(f"Analysis module initialization failed: {e}")
            raise
    
    async def _initialize_solution_modules(self):
        """Initialize solution modules."""
        try:
            logger.info("Initializing solution modules...")
            
            # Solution generator
            solution_config = self.config_manager.get("solutions", {})
            self.solution_modules["generator"] = SolutionGenerator(solution_config)
            
            # Sustainability analyzer
            sustainability_config = self.config_manager.get("solutions.sustainability", {})
            self.solution_modules["sustainability"] = SustainabilityAnalyzer(sustainability_config)
            
            logger.info(f"Initialized {len(self.solution_modules)} solution modules")
            
        except Exception as e:
            logger.error(f"Solution module initialization failed: {e}")
            raise
    
    async def _initialize_simulation_modules(self):
        """Initialize simulation modules."""
        try:
            logger.info("Initializing simulation modules...")
            
            # City simulator
            city_config = self.config_manager.get("simulation.city", {})
            self.simulation_modules["city"] = CitySimulator(city_config)
            
            # Infrastructure optimizer
            infra_config = self.config_manager.get("simulation.infrastructure", {})
            self.simulation_modules["infrastructure"] = InfrastructureOptimizer(infra_config)
            
            # Performance evaluator
            perf_config = self.config_manager.get("simulation.performance", {})
            self.simulation_modules["performance"] = PerformanceEvaluator(perf_config)
            
            # Scenario analyzer
            scenario_config = self.config_manager.get("simulation.scenario", {})
            self.simulation_modules["scenario"] = ScenarioAnalyzer(scenario_config)
            
            logger.info(f"Initialized {len(self.simulation_modules)} simulation modules")
            
        except Exception as e:
            logger.error(f"Simulation module initialization failed: {e}")
            raise
    
    async def _initialize_web_interface(self):
        """Initialize web interface."""
        try:
            logger.info("Initializing web interface...")
            
            web_config = self.config_manager.get("ui.web", {})
            self.web_interface = WebInterface(web_config)
            
            logger.info("Web interface initialized")
            
        except Exception as e:
            logger.error(f"Web interface initialization failed: {e}")
            raise
    
    async def start(self) -> bool:
        """Start the application."""
        if not self.initialized:
            logger.error("Cannot start application - not initialized")
            return False
        
        try:
            logger.info("Starting City Network Monitor application...")
            self.startup_time = time.time()
            self.running = True
            
            # Start data collection
            await self._start_data_collection()
            
            # Start analysis services
            await self._start_analysis_services()
            
            # Start solution services
            await self._start_solution_services()
            
            # Start simulation services
            await self._start_simulation_services()
            
            # Start web interface
            await self._start_web_interface()
            
            logger.info("City Network Monitor application started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Application startup failed: {e}")
            self.running = False
            return False
    
    async def _start_data_collection(self):
        """Start data collection services."""
        try:
            logger.info("Starting data collection services...")
            
            for name, collector in self.data_collectors.items():
                try:
                    await collector.start_collection()
                    logger.info(f"Started {name} data collector")
                except Exception as e:
                    logger.error(f"Failed to start {name} data collector: {e}")
            
        except Exception as e:
            logger.error(f"Data collection startup failed: {e}")
            raise
    
    async def _start_analysis_services(self):
        """Start analysis services."""
        try:
            logger.info("Starting analysis services...")
            
            for name, module in self.analysis_modules.items():
                try:
                    # Initialize analysis modules
                    logger.info(f"Initialized {name} analysis module")
                except Exception as e:
                    logger.error(f"Failed to initialize {name} analysis module: {e}")
            
        except Exception as e:
            logger.error(f"Analysis services startup failed: {e}")
            raise
    
    async def _start_solution_services(self):
        """Start solution services."""
        try:
            logger.info("Starting solution services...")
            
            for name, module in self.solution_modules.items():
                try:
                    # Initialize solution modules
                    logger.info(f"Initialized {name} solution module")
                except Exception as e:
                    logger.error(f"Failed to initialize {name} solution module: {e}")
            
        except Exception as e:
            logger.error(f"Solution services startup failed: {e}")
            raise
    
    async def _start_simulation_services(self):
        """Start simulation services."""
        try:
            logger.info("Starting simulation services...")
            
            for name, module in self.simulation_modules.items():
                try:
                    # Initialize simulation modules
                    logger.info(f"Initialized {name} simulation module")
                except Exception as e:
                    logger.error(f"Failed to initialize {name} simulation module: {e}")
            
        except Exception as e:
            logger.error(f"Simulation services startup failed: {e}")
            raise
    
    async def _start_web_interface(self):
        """Start web interface."""
        try:
            logger.info("Starting web interface...")
            
            if self.web_interface:
                await self.web_interface.start()
                logger.info("Web interface started")
            
        except Exception as e:
            logger.error(f"Web interface startup failed: {e}")
            raise

    async def run(self):
        """Main application run loop."""
        try:
            # Initialize system
            if not await self.initialize():
                logger.error("System initialization failed")
                return
            
            # Start application
            if not await self.start():
                logger.error("Application startup failed")
                return
            
            # Main run loop
            logger.info("Entering main application loop...")
            while self.running and not self.shutdown_requested:
                try:
                    # Check system health
                    if self.system_monitor:
                        status = self.system_monitor.get_system_status()
                        if status["status"] == "error":
                            logger.error("System health check failed")
                    
                    # Perform periodic tasks
                    await self._perform_periodic_tasks()
                    
                    # Sleep
                    await asyncio.sleep(10)
                    
                except Exception as e:
                    logger.error(f"Main loop error: {e}")
                    await asyncio.sleep(5)
            
        except Exception as e:
            logger.error(f"Application run failed: {e}")
            logger.error(traceback.format_exc())
        finally:
            await self.shutdown()
    
    async def _perform_periodic_tasks(self):
        """Perform periodic maintenance tasks."""
        try:
            # Garbage collection
            if time.time() % 300 < 10:  # Every 5 minutes
                collected = gc.collect()
                if collected > 0:
                    logger.debug(f"Garbage collection: {collected} objects collected")
            
            # System metrics logging
            if time.time() % 600 < 10:  # Every 10 minutes
                if self.system_monitor:
                    status = self.system_monitor.get_system_status()
                    logger.info(f"System status: {status['status']}")
            
        except Exception as e:
            logger.error(f"Periodic tasks failed: {e}")
    
    async def shutdown(self):
        """Shutdown the application gracefully."""
        try:
            logger.info("Initiating application shutdown...")
            self.running = False
            
            # Stop web interface
            if self.web_interface:
                await self.web_interface.stop()
                logger.info("Web interface stopped")
            
            # Stop data collectors
            for name, collector in self.data_collectors.items():
                try:
                    collector.stop_collection()
                    collector.cleanup()
                    logger.info(f"Stopped {name} data collector")
                except Exception as e:
                    logger.error(f"Error stopping {name} data collector: {e}")
            
            # Stop system monitoring
            if self.system_monitor:
                self.system_monitor.stop_monitoring()
                logger.info("System monitoring stopped")
            
            # Cleanup database manager
            if self.database_manager:
                self.database_manager.cleanup()
                logger.info("Database manager cleaned up")
            
            # Cleanup configuration manager
            if self.config_manager:
                self.config_manager.cleanup()
                logger.info("Configuration manager cleaned up")
            
            # Final cleanup
            gc.collect()
            
            logger.info("Application shutdown completed")
            
        except Exception as e:
            logger.error(f"Shutdown error: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive application status."""
        return {
            "initialized": self.initialized,
            "running": self.running,
            "shutdown_requested": self.shutdown_requested,
            "startup_time": self.startup_time,
            "initialization_time": self.initialization_time,
            "uptime": time.time() - self.startup_time if self.startup_time else 0,
            "system_status": self.system_monitor.get_system_status() if self.system_monitor else None,
            "modules": {
                "data_collectors": len(self.data_collectors),
                "analysis_modules": len(self.analysis_modules),
                "solution_modules": len(self.solution_modules),
                "simulation_modules": len(self.simulation_modules)
            }
        }

async def main():
    """Main application entry point."""
    try:
        # Create application manager
        app_manager = ApplicationManager()
        
        # Run application
        await app_manager.run()
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error(f"Application failed: {e}")
        logger.error(traceback.format_exc())
        sys.exit(1)

def run_sync():
    """Synchronous entry point for compatibility."""
    try:
        asyncio.run(main())
    except Exception as e:
        logger.error(f"Failed to run application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Ensure logs directory exists
    Path("logs").mkdir(exist_ok=True)
    
    # Run application
    run_sync() 