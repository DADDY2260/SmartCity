"""
Live Infrastructure System for Mumbai
====================================

This module serves as the main orchestrator for the real-time Mumbai infrastructure
monitoring and management system. It integrates all real-time modules and runs
continuous cycles of data collection, problem detection, solution generation,
and simulation.

Features:
- Real-time data collection from multiple sources
- Live AI-powered problem detection
- Real-time solution simulation
- Continuous monitoring and alerting
- Mumbai-specific infrastructure management
- WebSocket-based real-time updates
"""

import asyncio
import logging
import json
import time
import os
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import websockets
import asyncio_mqtt as aiomqtt
from concurrent.futures import ThreadPoolExecutor
import redis
import numpy as np

class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle non-serializable objects."""
    def default(self, obj):
        if isinstance(obj, (bool, np.bool_)):
            return bool(obj)
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        elif isinstance(obj, (datetime,)):
            return obj.isoformat()
        elif isinstance(obj, (set, frozenset)):
            return list(obj)
        elif isinstance(obj, (complex,)):
            return str(obj)
        return super().default(obj)

# Import our real-time modules
from real_time_monitor import RealTimeInfrastructureMonitor
from live_ai_detector import LiveAIProblemDetector
from live_simulation_engine import LiveSimulationEngine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SystemCycle:
    """Structure for a complete system cycle."""
    cycle_id: str
    timestamp: str
    data_collection: Dict[str, Any]
    problems_detected: List[Any]
    solutions_generated: List[Any]
    simulations_run: List[Any]
    alerts_generated: List[Any]
    cycle_duration: float
    status: str

@dataclass
class LiveDashboardData:
    """Structure for live dashboard data."""
    timestamp: str
    system_status: str
    active_alerts: List[Any]
    infrastructure_health: Dict[str, Any]
    recent_problems: List[Any]
    solutions_in_progress: List[Any]
    weather_conditions: Dict[str, Any]
    traffic_conditions: Dict[str, Any]

class LiveInfrastructureSystem:
    """
    Main orchestrator for the real-time Mumbai infrastructure system.
    
    This class integrates all real-time modules and runs continuous cycles
    of data collection, problem detection, solution generation, and simulation.
    """
    
    def __init__(self):
        """Initialize the live infrastructure system."""
        self.logger = logging.getLogger(__name__)
        
        # Initialize real-time modules
        self.monitor = RealTimeInfrastructureMonitor()
        self.detector = LiveAIProblemDetector()
        self.simulator = LiveSimulationEngine()
        
        # System configuration
        self.cycle_interval = 30  # seconds
        self.max_cycles = 1000  # maximum cycles to run
        self.alert_threshold = 0.7  # threshold for generating alerts
        
        # System state
        self.is_running = False
        self.current_cycle = 0
        self.system_start_time = None
        
        # Data storage
        self.cycle_history = []
        self.active_alerts = []
        self.infrastructure_health = {}
        
        # Store latest detected problems and solutions for API access
        self.latest_problems = []
        self.latest_solutions = []
        self.latest_maintenance = []  # Track maintenance records
        self.latest_problems_timestamp = None
        self.latest_solutions_timestamp = None
        
        # WebSocket and MQTT connections
        self.websocket_server = None
        self.mqtt_client = None
        self.connected_clients = set()
        
        # Redis connection
        self.redis_client = None
        
        # Performance metrics
        self.performance_metrics = {
            'total_cycles': 0,
            'average_cycle_time': 0.0,
            'total_alerts': 0,
            'problems_detected': 0,
            'solutions_generated': 0
        }
        
        self.logger.info("LiveInfrastructureSystem initialized")
    
    async def initialize(self):
        """Initialize all system components."""
        try:
            self.logger.info("Initializing Live Infrastructure System...")
            
            # Initialize Redis connection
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
            
            # Initialize real-time modules
            monitor_ready = await self.monitor.initialize()
            detector_ready = await self.detector.initialize()
            simulator_ready = await self.simulator.initialize()
            
            if not all([monitor_ready, detector_ready, simulator_ready]):
                self.logger.error("Some modules failed to initialize")
                return False
            
            # Initialize WebSocket server
            await self._initialize_websocket_server()
            
            # Initialize MQTT client
            await self._initialize_mqtt_client()
            
            self.logger.info("Live Infrastructure System initialization completed")
            return True
            
        except Exception as e:
            self.logger.error(f"System initialization failed: {e}")
            return False
    
    async def _initialize_websocket_server(self):
        """Initialize WebSocket server for real-time updates."""
        try:
            # Create a proper handler function that matches websockets.serve expectations
            async def websocket_handler(websocket):
                await self._handle_websocket_connection(websocket, "/")
            
            # Start WebSocket server with the wrapper function
            self.websocket_server = await websockets.serve(
                websocket_handler,
                "localhost",
                8765
            )
            self.logger.info("WebSocket server started on localhost:8765")
            
        except Exception as e:
            self.logger.warning(f"WebSocket server initialization failed: {e}")
    
    async def _initialize_mqtt_client(self):
        """Initialize MQTT client for IoT device communication."""
        try:
            # Initialize MQTT client. Some versions of asyncio-mqtt require hostname
            # to be provided in the constructor. We handle both cases robustly.
            try:
                self.mqtt_client = aiomqtt.Client("localhost")
            except TypeError:
                # Fallback for versions that don't accept hostname in constructor
                self.mqtt_client = aiomqtt.Client()

            # Try to connect without args first, then with explicit hostname
            try:
                await self.mqtt_client.connect()
            except TypeError:
                await self.mqtt_client.connect("localhost")
            
            # Subscribe to relevant topics
            await self.mqtt_client.subscribe("mumbai/infrastructure/#")
            await self.mqtt_client.subscribe("mumbai/sensors/#")
            await self.mqtt_client.subscribe("mumbai/alerts/#")
            
            self.logger.info("MQTT client initialized and subscribed")
            
        except Exception as e:
            self.logger.warning(f"MQTT client initialization failed: {e}")
    
    async def start_system(self):
        """Start the live infrastructure system."""
        try:
            if not self.is_running:
                self.is_running = True
                self.system_start_time = datetime.now(timezone.utc)
                self.logger.info("Starting Live Infrastructure System...")
                
                # Start background tasks
                asyncio.create_task(self._run_continuous_cycles())
                asyncio.create_task(self._monitor_system_health())
                asyncio.create_task(self._process_mqtt_messages())
                
                self.logger.info("Live Infrastructure System started successfully")
                return True
            else:
                self.logger.warning("System is already running")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to start system: {e}")
            return False
    
    async def stop_system(self):
        """Stop the live infrastructure system."""
        try:
            if self.is_running:
                self.is_running = False
                self.logger.info("Stopping Live Infrastructure System...")
                
                # Wait for current cycle to complete
                await asyncio.sleep(5)
                
                self.logger.info("Live Infrastructure System stopped")
                return True
            else:
                self.logger.warning("System is not running")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to stop system: {e}")
            return False
    
    async def _run_continuous_cycles(self):
        """Run continuous system cycles."""
        try:
            while self.is_running and self.current_cycle < self.max_cycles:
                cycle_start_time = time.time()
                
                self.logger.info(f"Starting cycle {self.current_cycle + 1}")
                
                # Run a complete system cycle
                cycle_result = await self._run_single_cycle()
                
                # Store cycle results
                self.cycle_history.append(cycle_result)
                
                # Store latest problems and solutions for API access
                if cycle_result.problems_detected:
                    # Convert DetectedProblem objects to dictionaries
                    problems_list = []
                    
                    def convert_numpy_types(obj):
                        """Convert numpy types to Python native types for JSON serialization."""
                        import numpy as np
                        if isinstance(obj, (np.integer, np.floating)):
                            return obj.item()
                        elif isinstance(obj, (np.bool_, np.bool)):
                            return bool(obj)
                        elif isinstance(obj, np.ndarray):
                            return obj.tolist()
                        elif isinstance(obj, dict):
                            return {k: convert_numpy_types(v) for k, v in obj.items()}
                        elif isinstance(obj, (list, tuple)):
                            return [convert_numpy_types(item) for item in obj]
                        return obj
                    
                    for problem in cycle_result.problems_detected:
                        if hasattr(problem, '__dict__'):
                            problem_dict = problem.__dict__.copy()
                            # Convert numpy types to Python native types
                            problem_dict = convert_numpy_types(problem_dict)
                            # Ensure all required fields are present
                            problem_dict['id'] = problem_dict.get('problem_id', f"PROB_{int(time.time())}_{hash(str(problem_dict)) % 10000}")
                            problem_dict['title'] = problem_dict.get('description', 'Infrastructure Problem')[:50]
                            if 'timestamp' not in problem_dict or not problem_dict['timestamp']:
                                problem_dict['timestamp'] = cycle_result.timestamp
                            if 'coordinates' not in problem_dict or not problem_dict['coordinates']:
                                problem_dict['coordinates'] = self.detector.mumbai_locations.get(problem_dict.get('location', 'Mumbai'), (19.0760, 72.8777))
                            problem_dict['location_coords'] = problem_dict['coordinates']
                            problem_dict['ai_confidence'] = problem_dict.get('confidence', 0.85)
                            problem_dict['detection_method'] = 'AI Analysis + Sentiment Analysis'
                            problems_list.append(problem_dict)
                        else:
                            # Already a dictionary, but still convert numpy types
                            problems_list.append(convert_numpy_types(problem))
                    
                    self.latest_problems = problems_list
                    self.latest_problems_timestamp = cycle_result.timestamp
                    self.logger.info(f"📝 Stored {len(self.latest_problems)} latest problems for API access")
                
                if cycle_result.solutions_generated:
                    # Convert solution objects to dictionaries
                    solutions_list = []
                    
                    def convert_numpy_types(obj):
                        """Convert numpy types to Python native types for JSON serialization."""
                        import numpy as np
                        if isinstance(obj, (np.integer, np.floating)):
                            return obj.item()
                        elif isinstance(obj, (np.bool_, np.bool)):
                            return bool(obj)
                        elif isinstance(obj, np.ndarray):
                            return obj.tolist()
                        elif isinstance(obj, dict):
                            return {k: convert_numpy_types(v) for k, v in obj.items()}
                        elif isinstance(obj, (list, tuple)):
                            return [convert_numpy_types(item) for item in obj]
                        return obj
                    
                    for solution in cycle_result.solutions_generated:
                        if hasattr(solution, '__dict__'):
                            solution_dict = solution.__dict__.copy()
                            # Convert numpy types to Python native types
                            solutions_list.append(convert_numpy_types(solution_dict))
                        else:
                            # Already a dictionary, but still convert numpy types
                            solutions_list.append(convert_numpy_types(solution))
                    
                    self.latest_solutions = solutions_list
                    self.latest_solutions_timestamp = cycle_result.timestamp
                    self.logger.info(f"💡 Stored {len(self.latest_solutions)} latest solutions for API access")
                    
                    # Save solutions to file for ML training collection
                    await self._save_solutions_to_file(solutions_list)
                
                # Update performance metrics
                cycle_duration = time.time() - cycle_start_time
                self._update_performance_metrics(cycle_duration, cycle_result)
                
                # Broadcast updates to connected clients
                await self._broadcast_cycle_update(cycle_result)
                
                self.current_cycle += 1
                
                # Wait for next cycle
                await asyncio.sleep(self.cycle_interval)
                
        except Exception as e:
            self.logger.error(f"Continuous cycles failed: {e}")
            self.is_running = False
    
    async def _run_single_cycle(self) -> SystemCycle:
        """Run a single system cycle."""
        try:
            cycle_start_time = time.time()
            cycle_id = f"CYCLE_{int(time.time())}"
            
            self.logger.info(f"Running cycle {cycle_id}")
            
            # Phase 1: Data Collection
            self.logger.info("Phase 1: Collecting real-time data...")
            data_collection = await self.monitor.collect_all_data()
            
            # Phase 2: Problem Detection
            self.logger.info("Phase 2: Detecting infrastructure problems...")
            problems_detected = []
            if 'mumbai_complaints' in data_collection:
                complaints = data_collection['mumbai_complaints'].get('data', [])
                problems_detected = await self.detector.analyze_live_complaints(complaints)
            
            # Phase 3: Solution Generation
            self.logger.info("Phase 3: Generating solutions...")
            solutions_generated = await self.detector.generate_solutions(problems_detected)
            
            # Phase 4: Solution Simulation
            self.logger.info("Phase 4: Simulating solutions...")
            simulations_run = []
            for solution in solutions_generated:
                simulation = await self.simulator.simulate_solution_live(
                    solution,
                    solution.get('location', 'Mumbai'),
                    data_collection
                )
                simulations_run.append(simulation)
            
            # Phase 5: Alert Generation
            self.logger.info("Phase 5: Generating alerts...")
            alerts_generated = await self._generate_system_alerts(
                problems_detected, solutions_generated, simulations_run
            )
            
            # Calculate cycle duration
            cycle_duration = time.time() - cycle_start_time
            
            # Create cycle result
            cycle_result = SystemCycle(
                cycle_id=cycle_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                data_collection=data_collection,
                problems_detected=problems_detected,
                solutions_generated=solutions_generated,
                simulations_run=simulations_run,
                alerts_generated=alerts_generated,
                cycle_duration=cycle_duration,
                status='completed'
            )
            
            self.logger.info(f"Cycle {cycle_id} completed in {cycle_duration:.2f}s")
            return cycle_result
            
        except Exception as e:
            self.logger.error(f"Single cycle failed: {e}")
            # Return failed cycle result
            return SystemCycle(
                cycle_id=f"CYCLE_{int(time.time())}",
                timestamp=datetime.now(timezone.utc).isoformat(),
                data_collection={},
                problems_detected=[],
                solutions_generated=[],
                simulations_run=[],
                alerts_generated=[],
                cycle_duration=0.0,
                status='failed'
            )
    
    async def _generate_solution_for_problem(self, problem: Any) -> Optional[Dict[str, Any]]:
        """Generate a solution for a detected problem."""
        try:
            # Extract problem details
            problem_category = getattr(problem, 'category', 'unknown')
            problem_location = getattr(problem, 'location', 'Mumbai')
            problem_severity = getattr(problem, 'severity', 'medium')
            
            # Generate solution based on problem type
            estimated_cost = self._estimate_solution_cost(problem_category, problem_location)
            timeline_str = self._estimate_solution_timeline(problem_category, problem_severity)
            
            # Parse timeline to days
            import re
            timeline_days = 30  # Default
            if isinstance(timeline_str, str):
                numbers = re.findall(r'\d+', timeline_str)
                if numbers:
                    days = float(numbers[0])
                    if 'week' in timeline_str.lower():
                        days = days * 7
                    elif 'month' in timeline_str.lower() or 'mo' in timeline_str.lower():
                        days = days * 30
                    timeline_days = days
            
            # Generate solution with all fields needed by collector
            solution = {
                'solution_id': f"SOL_{int(time.time())}",
                'id': f"SOL_{int(time.time())}",  # Alias for collector
                'problem_id': getattr(problem, 'problem_id', 'unknown'),
                'problem_type': problem_category,
                'category': problem_category,  # Alias for collector
                'location': problem_location,
                'severity': problem_severity,
                'type': f"{problem_category}_improvement",
                'solution_type': f"{problem_category}_improvement",  # For collector
                'complexity': self._assess_solution_complexity(problem_severity),
                'description': self._generate_solution_description(problem_category, problem_location),
                'priority': self._calculate_solution_priority(problem_severity),
                'estimated_cost': estimated_cost,
                'cost': estimated_cost,  # Alias for collector
                'timeline': timeline_str,
                'implementation_days': timeline_days,  # Numeric days for collector
                'duration': timeline_days,  # Alias
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'created_at': datetime.now(timezone.utc).isoformat(),  # For collector
                # Fields for ML training (will be updated based on outcomes)
                'success_rate': 0.7,  # Default 70% success rate
                'resolution_time_hours': timeline_days * 24,  # Estimate
                'recurrence_within_30_days': 0  # Will be tracked over time
            }
            
            return solution
            
        except Exception as e:
            self.logger.warning(f"Solution generation failed: {e}")
            return None
    
    def _assess_solution_complexity(self, severity: str) -> str:
        """Assess the complexity of a solution based on problem severity."""
        complexity_mapping = {
            'low': 'low',
            'medium': 'medium',
            'high': 'high',
            'critical': 'critical'
        }
        return complexity_mapping.get(severity, 'medium')
    
    def _generate_solution_description(self, category: str, location: str) -> str:
        """Generate a description for a solution."""
        descriptions = {
            'road': f'Smart infrastructure upgrade for {location} road network',
            'water': f'Advanced water management system for {location}',
            'power': f'Smart grid enhancement for {location} power infrastructure',
            'waste': f'Intelligent waste management solution for {location}',
            'transport': f'Smart transport optimization for {location}'
        }
        return descriptions.get(category, f'Infrastructure improvement for {location}')
    
    def _calculate_solution_priority(self, severity: str) -> str:
        """Calculate the priority of a solution."""
        priority_mapping = {
            'low': 'low',
            'medium': 'medium',
            'high': 'high',
            'critical': 'urgent'
        }
        return priority_mapping.get(severity, 'medium')
    
    def _estimate_solution_cost(self, category: str, location: str) -> float:
        """Estimate the cost of a solution."""
        base_costs = {
            'road': 50,
            'water': 40,
            'power': 80,
            'waste': 25,
            'transport': 60
        }
        
        base_cost = base_costs.get(category, 40)
        
        # Location multiplier
        if location in ['Bandra Kurla Complex', 'Nariman Point']:
            return base_cost * 1.5
        elif location in ['Andheri', 'Bandra West']:
            return base_cost * 1.2
        else:
            return base_cost
    
    def _estimate_solution_timeline(self, category: str, severity: str) -> str:
        """Estimate the timeline for implementing a solution."""
        base_timelines = {
            'road': '4-8 weeks',
            'water': '6-12 weeks',
            'power': '2-4 weeks',
            'waste': '2-6 weeks',
            'transport': '4-10 weeks'
        }
        
        base_timeline = base_timelines.get(category, '4-8 weeks')
        
        if severity == 'critical':
            return f"Urgent: {base_timeline}"
        elif severity == 'high':
            return f"High priority: {base_timeline}"
        else:
            return base_timeline
    
    async def _save_solutions_to_file(self, solutions: List[Dict[str, Any]]):
        """Save solutions to file for ML training collection."""
        try:
            from pathlib import Path
            import json
            
            # Create solutions directory
            solutions_dir = Path("data/solutions")
            solutions_dir.mkdir(parents=True, exist_ok=True)
            
            # Save solutions to JSON file
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            solutions_file = solutions_dir / f"solutions_{timestamp}.json"
            
            with open(solutions_file, 'w', encoding='utf-8') as f:
                json.dump(solutions, f, indent=2, default=str)
            
            self.logger.info(f"💾 Saved {len(solutions)} solutions to {solutions_file}")
        except Exception as e:
            self.logger.warning(f"Failed to save solutions to file: {e}")
    
    async def _track_maintenance(self, solution: Dict[str, Any], status: str = "implemented"):
        """
        Track maintenance when a solution is implemented.
        
        Args:
            solution: Solution dictionary that was implemented
            status: Status of the maintenance (implemented, completed, failed)
        """
        try:
            from pathlib import Path
            import json
            
            # Create maintenance directory
            maintenance_dir = Path("data/maintenance")
            maintenance_dir.mkdir(parents=True, exist_ok=True)
            
            # Create maintenance record
            maintenance_record = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'created_at': datetime.now(timezone.utc).isoformat(),
                'maintenance_type': solution.get('solution_type', solution.get('type', 'routine')),
                'type': solution.get('solution_type', solution.get('type', 'routine')),
                'component': solution.get('problem_type', solution.get('category', 'unknown')),
                'infrastructure_type': solution.get('problem_type', solution.get('category', 'unknown')),
                'cost': solution.get('cost', solution.get('estimated_cost', 0)),
                'estimated_cost': solution.get('cost', solution.get('estimated_cost', 0)),
                'duration_hours': solution.get('implementation_days', 0) * 24,
                'duration': solution.get('implementation_days', 0) * 24,
                'solution_id': solution.get('id', solution.get('solution_id', 'unknown')),
                'problem_id': solution.get('problem_id', 'unknown'),
                'location': solution.get('location', 'Mumbai'),
                'status': status,
                'days_since_last_maintenance': 0,  # Will be calculated based on history
                'failure_within_30_days': 0  # Will be updated if failure occurs
            }
            
            # Save maintenance record
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            maintenance_file = maintenance_dir / f"maintenance_{timestamp}.json"
            
            with open(maintenance_file, 'w', encoding='utf-8') as f:
                json.dump([maintenance_record], f, indent=2, default=str)
            
            # Also store in latest_maintenance for API access
            if not hasattr(self, 'latest_maintenance'):
                self.latest_maintenance = []
            self.latest_maintenance.append(maintenance_record)
            
            # Keep only last 100 maintenance records in memory
            if len(self.latest_maintenance) > 100:
                self.latest_maintenance = self.latest_maintenance[-100:]
            
            self.logger.info(f"📋 Tracked maintenance: {maintenance_record['maintenance_type']} for {maintenance_record['component']}")
        except Exception as e:
            self.logger.warning(f"Failed to track maintenance: {e}")
    
    async def _generate_system_alerts(self, problems: List[Any], 
                                    solutions: List[Any], 
                                    simulations: List[Any]) -> List[Dict[str, Any]]:
        """Generate system alerts based on cycle results."""
        try:
            alerts = []
            current_time = datetime.now(timezone.utc).isoformat()
            
            # Problem-based alerts
            for problem in problems:
                if hasattr(problem, 'severity') and problem.severity in ['high', 'critical']:
                    alerts.append({
                        'alert_id': f"ALERT_{int(time.time())}",
                        'timestamp': current_time,
                        'type': 'problem_detected',
                        'severity': problem.severity,
                        'message': f"Critical {getattr(problem, 'category', 'infrastructure')} problem detected in {getattr(problem, 'location', 'Mumbai')}",
                        'data': asdict(problem) if hasattr(problem, '__dict__') else str(problem)
                    })
            
            # Solution-based alerts
            for solution in solutions:
                if solution.get('priority') == 'urgent':
                    alerts.append({
                        'alert_id': f"ALERT_{int(time.time())}",
                        'timestamp': current_time,
                        'type': 'urgent_solution',
                        'severity': 'high',
                        'message': f"Urgent solution required for {solution.get('problem_type', 'infrastructure')} issue in {solution.get('location', 'Mumbai')}",
                        'data': solution
                    })
            
            # Simulation-based alerts
            for simulation in simulations:
                if hasattr(simulation, 'success_probability') and simulation.success_probability < 0.5:
                    alerts.append({
                        'alert_id': f"ALERT_{int(time.time())}",
                        'timestamp': current_time,
                        'type': 'low_success_probability',
                        'severity': 'medium',
                        'message': f"Low success probability ({simulation.success_probability:.2f}) for solution in {getattr(simulation, 'location', 'Mumbai')}",
                        'data': asdict(simulation) if hasattr(simulation, '__dict__') else str(simulation)
                    })
            
            # Store alerts
            self.active_alerts.extend(alerts)
            
            # Keep only recent alerts (last 100)
            if len(self.active_alerts) > 100:
                self.active_alerts = self.active_alerts[-100:]
            
            return alerts
            
        except Exception as e:
            self.logger.warning(f"Alert generation failed: {e}")
            return []
    
    async def _monitor_system_health(self):
        """Monitor system health and performance."""
        try:
            while self.is_running:
                # Check system components
                if asyncio.iscoroutinefunction(self.monitor.get_system_status):
                    monitor_status = await self.monitor.get_system_status()
                else:
                    monitor_status = self.monitor.get_system_status()
                
                if asyncio.iscoroutinefunction(self.detector.get_system_status):
                    detector_status = await self.detector.get_system_status()
                else:
                    detector_status = self.detector.get_system_status()
                
                if asyncio.iscoroutinefunction(self.simulator.get_system_status):
                    simulator_status = await self.simulator.get_system_status()
                else:
                    simulator_status = self.simulator.get_system_status()
                
                # Update infrastructure health
                self.infrastructure_health = {
                    'monitor': monitor_status,
                    'detector': detector_status,
                    'simulator': simulator_status,
                    'overall': 'healthy' if all([
                        monitor_status.get('status') == 'operational',
                        detector_status.get('status') == 'operational',
                        simulator_status.get('status') == 'operational'
                    ]) else 'degraded'
                }
                
                # Check for system issues
                if self.infrastructure_health['overall'] == 'degraded':
                    self.logger.warning("System health degraded - some components not operational")
                
                await asyncio.sleep(60)  # Check every minute
                
        except Exception as e:
            self.logger.error(f"System health monitoring failed: {e}")
    
    async def _process_mqtt_messages(self):
        """Process incoming MQTT messages from IoT devices."""
        try:
            if self.mqtt_client:
                async with self.mqtt_client.messages() as messages:
                    async for message in messages:
                        try:
                            # Parse message
                            topic = message.topic.value
                            payload = message.payload.decode()
                            data = json.loads(payload)
                            
                            # Process based on topic
                            if topic.startswith("mumbai/sensors/"):
                                await self._process_sensor_data(topic, data)
                            elif topic.startswith("mumbai/alerts/"):
                                await self._process_device_alert(topic, data)
                            
                        except Exception as e:
                            self.logger.warning(f"MQTT message processing failed: {e}")
                            
        except Exception as e:
            self.logger.error(f"MQTT message processing failed: {e}")
    
    async def _process_sensor_data(self, topic: str, data: Dict[str, Any]):
        """Process sensor data from IoT devices."""
        try:
            self.logger.info(f"Processing sensor data from {topic}")
            
            # Store sensor data in Redis if available
            if self.redis_client:
                sensor_key = f"sensor_data_{int(time.time())}"
                self.redis_client.setex(sensor_key, 3600, json.dumps(data))  # 1 hour TTL
            
            # Process based on sensor type
            sensor_type = topic.split('/')[-1]
            if sensor_type == 'traffic':
                await self._process_traffic_sensor_data(data)
            elif sensor_type == 'weather':
                await self._process_weather_sensor_data(data)
            elif sensor_type == 'infrastructure':
                await self._process_infrastructure_sensor_data(data)
            
        except Exception as e:
            self.logger.warning(f"Sensor data processing failed: {e}")
    
    async def _process_device_alert(self, topic: str, data: Dict[str, Any]):
        """Process device alerts from IoT devices."""
        try:
            self.logger.info(f"Processing device alert from {topic}")
            
            # Create system alert
            alert = {
                'alert_id': f"DEVICE_ALERT_{int(time.time())}",
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'type': 'device_alert',
                'severity': data.get('severity', 'medium'),
                'message': data.get('message', 'Device alert received'),
                'data': data
            }
            
            # Add to active alerts
            self.active_alerts.append(alert)
            
        except Exception as e:
            self.logger.warning(f"Device alert processing failed: {e}")
    
    async def _process_traffic_sensor_data(self, data: Dict[str, Any]):
        """Process traffic sensor data."""
        # Implementation for traffic sensor data processing
        pass
    
    async def _process_weather_sensor_data(self, data: Dict[str, Any]):
        """Process weather sensor data."""
        # Implementation for weather sensor data processing
        pass
    
    async def _process_infrastructure_sensor_data(self, data: Dict[str, Any]):
        """Process infrastructure sensor data."""
        # Implementation for infrastructure sensor data processing
        pass
    
    async def _handle_websocket_connection(self, websocket, path):
        """Handle WebSocket connections for real-time updates."""
        try:
            self.connected_clients.add(websocket)
            self.logger.info(f"WebSocket client connected from {websocket.remote_address}. Total clients: {len(self.connected_clients)}")
            self.logger.info(f"Connected clients: {[str(client.remote_address) for client in self.connected_clients]}")
            
            # Send initial connection confirmation
            try:
                await websocket.send(json.dumps({
                    "type": "connection_established",
                    "message": "Connected to Mumbai Infrastructure Monitor",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }, cls=CustomJSONEncoder))
            except Exception as e:
                self.logger.warning(f"Failed to send connection confirmation: {e}")
            
            try:
                async for message in websocket:
                    # Handle client messages if needed
                    try:
                        data = json.loads(message)
                        self.logger.info(f"WebSocket message received: {data}")
                        
                        # Handle different message types
                        if data.get("type") == "subscribe":
                            await websocket.send(json.dumps({
                                "type": "subscribed",
                                "message": "Subscribed to infrastructure updates",
                                "timestamp": datetime.now(timezone.utc).isoformat()
                            }, cls=CustomJSONEncoder))
                        elif data.get("type") == "ping":
                            await websocket.send(json.dumps({
                                "type": "pong",
                                "message": "pong",
                                "timestamp": datetime.now(timezone.utc).isoformat()
                            }, cls=CustomJSONEncoder))
                        
                    except json.JSONDecodeError:
                        self.logger.warning(f"Invalid JSON message: {message}")
                    except Exception as e:
                        self.logger.error(f"Error handling WebSocket message: {e}")
                        
            except websockets.exceptions.ConnectionClosed:
                self.logger.info("WebSocket connection closed by client")
            except Exception as e:
                self.logger.error(f"WebSocket message handling error: {e}")
                
        except Exception as e:
            self.logger.error(f"WebSocket connection handling failed: {e}")
        finally:
            self.connected_clients.discard(websocket)
            self.logger.info(f"WebSocket client disconnected. Total clients: {len(self.connected_clients)}")
    
    async def _broadcast_cycle_update(self, cycle_result: SystemCycle):
        """Broadcast cycle updates to connected WebSocket clients."""
        try:
            self.logger.info(f"Broadcasting to {len(self.connected_clients)} connected clients")
            if self.connected_clients:
                # Convert problems and solutions to dictionaries for JSON serialization
                recent_problems = []
                for problem in cycle_result.problems_detected[-5:]:
                    if hasattr(problem, '__dict__'):
                        recent_problems.append(problem.__dict__)
                    else:
                        recent_problems.append(problem)
                
                solutions_in_progress = []
                for solution in cycle_result.solutions_generated[-5:]:
                    if hasattr(solution, '__dict__'):
                        solutions_in_progress.append(solution.__dict__)
                    else:
                        solutions_in_progress.append(solution)
                
                # Create dashboard data
                dashboard_data = LiveDashboardData(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    system_status='operational',
                    active_alerts=self.active_alerts[-10:],  # Last 10 alerts
                    infrastructure_health=self.infrastructure_health,
                    recent_problems=recent_problems,  # Converted to dictionaries
                    solutions_in_progress=solutions_in_progress,  # Converted to dictionaries
                    weather_conditions=cycle_result.data_collection.get('mumbai_weather', {}).get('data', {}),
                    traffic_conditions=cycle_result.data_collection.get('mumbai_traffic', {}).get('summary', {})
                )
                
                # Convert to JSON with proper message format
                try:
                    message = json.dumps({
                        'type': 'system_status',
                        'data': {
                            'timestamp': dashboard_data.timestamp,
                            'system_status': dashboard_data.system_status,
                            'active_alerts': dashboard_data.active_alerts,
                            'infrastructure_health': dashboard_data.infrastructure_health,
                            'recent_problems': dashboard_data.recent_problems,
                            'solutions_in_progress': dashboard_data.solutions_in_progress,
                            'weather_conditions': dashboard_data.weather_conditions,
                            'traffic_conditions': dashboard_data.traffic_conditions
                        }
                    }, cls=CustomJSONEncoder)
                except Exception as e:
                    self.logger.error(f"JSON serialization failed: {e}")
                    self.logger.error(f"Dashboard data: {dashboard_data}")
                    # Try to serialize each field individually to identify the problematic one
                    for field_name, field_value in dashboard_data.__dict__.items():
                        try:
                            json.dumps(field_value, cls=CustomJSONEncoder)
                        except Exception as field_error:
                            self.logger.error(f"Field '{field_name}' serialization failed: {field_error}")
                            self.logger.error(f"Field value: {field_value} (type: {type(field_value)})")
                    raise
                
                # Broadcast to all connected clients
                websockets_to_remove = set()
                for websocket in self.connected_clients:
                    try:
                        # Send system status
                        await websocket.send(message)
                        
                        # Send problems detected
                        if cycle_result.problems_detected:
                            problems_data = []
                            for problem in cycle_result.problems_detected:
                                if hasattr(problem, '__dict__'):
                                    problems_data.append(problem.__dict__)
                                else:
                                    problems_data.append(problem)
                            
                            problems_message = json.dumps({
                                'type': 'problems_detected',
                                'data': problems_data
                            }, cls=CustomJSONEncoder)
                            await websocket.send(problems_message)
                        
                        # Send solutions generated
                        if cycle_result.solutions_generated:
                            solutions_data = []
                            for solution in cycle_result.solutions_generated:
                                if hasattr(solution, '__dict__'):
                                    solutions_data.append(solution.__dict__)
                                else:
                                    solutions_data.append(solution)
                            
                            solutions_message = json.dumps({
                                'type': 'solutions_generated',
                                'data': solutions_data
                            }, cls=CustomJSONEncoder)
                            await websocket.send(solutions_message)
                        
                        # Send alerts generated
                        if cycle_result.alerts_generated:
                            alerts_data = []
                            for alert in cycle_result.alerts_generated:
                                if hasattr(alert, '__dict__'):
                                    alerts_data.append(alert.__dict__)
                                else:
                                    alerts_data.append(alert)
                            
                            alerts_message = json.dumps({
                                'type': 'alerts_generated',
                                'data': alerts_data
                            }, cls=CustomJSONEncoder)
                            await websocket.send(alerts_message)
                            
                    except websockets.exceptions.ConnectionClosed:
                        self.logger.info(f"WebSocket connection closed during broadcast: {websocket.remote_address}")
                        websockets_to_remove.add(websocket)
                    except Exception as e:
                        self.logger.warning(f"Failed to send to client {websocket.remote_address}: {e}")
                        websockets_to_remove.add(websocket)
                
                # Remove disconnected clients
                self.connected_clients -= websockets_to_remove
                
        except Exception as e:
            self.logger.warning(f"Cycle update broadcast failed: {e}")
    
    def _update_performance_metrics(self, cycle_duration: float, cycle_result: SystemCycle):
        """Update system performance metrics."""
        try:
            self.performance_metrics['total_cycles'] += 1
            
            # Update average cycle time
            total_cycles = self.performance_metrics['total_cycles']
            current_avg = self.performance_metrics['average_cycle_time']
            self.performance_metrics['average_cycle_time'] = (
                (current_avg * (total_cycles - 1) + cycle_duration) / total_cycles
            )
            
            # Update other metrics
            self.performance_metrics['total_alerts'] += len(cycle_result.alerts_generated)
            self.performance_metrics['problems_detected'] += len(cycle_result.problems_detected)
            self.performance_metrics['solutions_generated'] += len(cycle_result.solutions_generated)
            
        except Exception as e:
            self.logger.warning(f"Performance metrics update failed: {e}")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get the current status of the live infrastructure system."""
        try:
            # Get status from modules (some may be async)
            monitor_status = None
            detector_status = None
            simulator_status = None
            
            if self.monitor:
                try:
                    if asyncio.iscoroutinefunction(self.monitor.get_system_status):
                        monitor_status = await self.monitor.get_system_status()
                    else:
                        monitor_status = self.monitor.get_system_status()
                except Exception as e:
                    monitor_status = {"status": "error", "message": str(e)}
            
            if self.detector:
                try:
                    if asyncio.iscoroutinefunction(self.detector.get_system_status):
                        detector_status = await self.detector.get_system_status()
                    else:
                        detector_status = self.detector.get_system_status()
                except Exception as e:
                    detector_status = {"status": "error", "message": str(e)}
            
            if self.simulator:
                try:
                    if asyncio.iscoroutinefunction(self.simulator.get_system_status):
                        simulator_status = await self.simulator.get_system_status()
                    else:
                        simulator_status = self.simulator.get_system_status()
                except Exception as e:
                    simulator_status = {"status": "error", "message": str(e)}
            
            return {
                'status': 'running' if self.is_running else 'stopped',
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'system_start_time': self.system_start_time.isoformat() if self.system_start_time else None,
                'current_cycle': self.current_cycle,
                'max_cycles': self.max_cycles,
                'cycle_interval': self.cycle_interval,
                'connected_clients': len(self.connected_clients),
                'infrastructure_health': self.infrastructure_health,
                'active_alerts_count': len(self.active_alerts),
                'performance_metrics': self.performance_metrics,
                'modules': {
                    'monitor': monitor_status,
                    'detector': detector_status,
                    'simulator': simulator_status
                }
            }
        except Exception as e:
            self.logger.error(f"Error getting system status: {e}")
            return {
                'status': 'error',
                'message': f'Failed to get system status: {str(e)}',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
    
    async def cleanup(self):
        """Cleanup all system resources."""
        try:
            self.logger.info("Cleaning up Live Infrastructure System...")
            
            # Stop the system if running
            if self.is_running:
                await self.stop_system()
            
            # Cleanup modules
            await self.monitor.cleanup()
            await self.detector.cleanup()
            await self.simulator.cleanup()
            
            # Close WebSocket server
            if self.websocket_server:
                self.websocket_server.close()
                await self.websocket_server.wait_closed()
            
            # Close MQTT client
            if self.mqtt_client:
                await self.mqtt_client.disconnect()
            
            # Close Redis connection
            if self.redis_client:
                self.redis_client.close()
            
            self.logger.info("Live Infrastructure System cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")

# Example usage
async def main():
    """Example usage of the live infrastructure system."""
    system = LiveInfrastructureSystem()
    
    try:
        # Initialize the system
        if await system.initialize():
            print("✅ Live Infrastructure System initialized successfully")
            
            # Start the system
            if await system.start_system():
                print("🚀 System started successfully")
                
                # Run for a few cycles
                await asyncio.sleep(120)  # Run for 2 minutes
                
                # Stop the system
                await system.stop_system()
                print("🛑 System stopped")
            
            else:
                print("❌ Failed to start system")
        
        else:
            print("❌ System initialization failed")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        await system.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
