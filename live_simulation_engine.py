"""
Live Simulation Engine for Mumbai Infrastructure
===============================================

This module provides real-time simulation capabilities for Mumbai's infrastructure,
including Monte Carlo simulations, weather impact assessment, and traffic pattern analysis.

Features:
- Real-time Monte Carlo simulations
- Weather impact modeling
- Traffic pattern simulation
- Infrastructure failure simulation
- Solution effectiveness assessment
- Mumbai-specific city modeling
"""

import asyncio
import logging
import json
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
import redis
import random

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SimulationParameters:
    """Parameters for infrastructure simulation."""
    simulation_id: str
    timestamp: str
    infrastructure_type: str
    location: str
    weather_conditions: Dict[str, Any]
    traffic_conditions: Dict[str, Any]
    time_of_day: str
    day_of_week: str
    monsoon_season: bool
    special_events: List[str]

@dataclass
class SimulationResult:
    """Results of infrastructure simulation."""
    simulation_id: str
    timestamp: str
    infrastructure_type: str
    location: str
    success_probability: float
    failure_probability: float
    expected_lifespan: float
    maintenance_frequency: float
    risk_factors: List[str]
    weather_impact: float
    traffic_impact: float
    cost_estimate: float
    recommendations: List[str]
    confidence_level: float

@dataclass
class SolutionSimulation:
    """Simulation results for proposed solutions."""
    solution_id: str
    timestamp: str
    problem_type: str
    location: str
    proposed_solution: str
    simulation_parameters: SimulationParameters
    effectiveness_score: float
    implementation_cost: float
    timeline_estimate: str
    risk_assessment: Dict[str, Any]
    success_probability: float
    alternative_solutions: List[str]

class LiveSimulationEngine:
    """
    Real-time simulation engine for Mumbai infrastructure.
    
    This class provides comprehensive simulation capabilities using
    advanced techniques including Monte Carlo methods, weather modeling,
    and traffic pattern analysis.
    """
    
    def __init__(self):
        """Initialize the simulation engine."""
        self.logger = logging.getLogger(__name__)
        self.redis_client = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Mumbai city model parameters
        self.city_model = {
            'total_area_km2': 603.4,
            'population': 20411274,  # 2021 estimate
            'climate_zone': 'tropical_wet_and_dry',
            'monsoon_months': [6, 7, 8, 9],
            'peak_traffic_hours': {
                'morning': {'start': 7, 'end': 10},
                'evening': {'start': 17, 'end': 20}
            },
            'infrastructure_density': {
                'roads': 'high',
                'water_supply': 'medium',
                'power_grid': 'high',
                'waste_management': 'medium',
                'public_transport': 'high'
            },
            'geographic_features': {
                'coastal': True,
                'hilly_terrain': True,
                'flood_prone_areas': ['Worli', 'Dadar', 'Mahim', 'Bandra'],
                'high_ground_areas': ['Malabar Hill', 'Pedder Road', 'Altamount Road']
            }
        }
        
        # Infrastructure simulation models
        self.simulation_models = {
            'road': {
                'base_failure_rate': 0.15,
                'weather_multipliers': {
                    'monsoon': 2.5,
                    'heavy_rain': 3.0,
                    'normal_rain': 1.5,
                    'dry': 1.0
                },
                'traffic_multipliers': {
                    'peak_hour': 1.8,
                    'normal_hour': 1.0,
                    'off_peak': 0.7
                },
                'maintenance_effectiveness': 0.7
            },
            'water': {
                'base_failure_rate': 0.08,
                'weather_multipliers': {
                    'monsoon': 2.0,
                    'heavy_rain': 2.5,
                    'normal_rain': 1.3,
                    'dry': 1.0
                },
                'pressure_multipliers': {
                    'high': 1.5,
                    'normal': 1.0,
                    'low': 0.8
                },
                'maintenance_effectiveness': 0.8
            },
            'power': {
                'base_failure_rate': 0.05,
                'weather_multipliers': {
                    'monsoon': 1.8,
                    'heavy_rain': 2.2,
                    'normal_rain': 1.2,
                    'dry': 1.0
                },
                'load_multipliers': {
                    'peak_hour': 1.6,
                    'normal_hour': 1.0,
                    'off_peak': 0.6
                },
                'maintenance_effectiveness': 0.9
            },
            'waste': {
                'base_failure_rate': 0.12,
                'weather_multipliers': {
                    'monsoon': 1.5,
                    'heavy_rain': 2.0,
                    'normal_rain': 1.2,
                    'dry': 1.0
                },
                'collection_frequency': {
                    'daily': 1.0,
                    'twice_daily': 0.8,
                    'alternate_day': 1.3
                },
                'maintenance_effectiveness': 0.6
            },
            'transport': {
                'base_failure_rate': 0.10,
                'weather_multipliers': {
                    'monsoon': 1.6,
                    'heavy_rain': 2.0,
                    'normal_rain': 1.3,
                    'dry': 1.0
                },
                'crowding_multipliers': {
                    'overcrowded': 1.8,
                    'normal': 1.0,
                    'underutilized': 0.8
                },
                'maintenance_effectiveness': 0.75
            }
        }
        
        # Monte Carlo simulation parameters
        self.monte_carlo_params = {
            'iterations': 1000,
            'confidence_level': 0.95,
            'random_seed': 42,
            'convergence_threshold': 0.01
        }
        
        # Performance metrics
        self.simulation_stats = {
            'total_simulations': 0,
            'successful_simulations': 0,
            'failed_simulations': 0,
            'average_simulation_time': 0.0,
            'last_simulation_time': None,
            'processing_times': []
        }
        
        # Simulation history
        self.simulation_history = []
        
        self.logger.info("LiveSimulationEngine initialized")
    
    async def initialize(self):
        """Initialize the simulation engine."""
        try:
            # Initialize Redis connection (if available)
            try:
                self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
                self.redis_client.ping()
                self.logger.info("Redis connection established")
            except Exception as e:
                self.logger.warning(f"Redis connection failed: {e}")
                self.redis_client = None
            
            # Set random seed for reproducible simulations
            np.random.seed(self.monte_carlo_params['random_seed'])
            random.seed(self.monte_carlo_params['random_seed'])
            
            self.logger.info("LiveSimulationEngine initialization completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Initialization failed: {e}")
            return False
    
    async def simulate_solution_live(self, solution: Dict[str, Any], 
                                   location: str, 
                                   current_conditions: Dict[str, Any]) -> SolutionSimulation:
        """
        Simulate a proposed solution in real-time.
        
        Args:
            solution: Dictionary containing solution details
            location: Location where solution will be implemented
            current_conditions: Current infrastructure and environmental conditions
            
        Returns:
            SolutionSimulation object with results
        """
        start_time = time.time()
        
        try:
            # Create simulation parameters
            infrastructure_type = solution.get('infrastructure_type') or solution.get('solution_type') or solution.get('type', 'unknown')
            sim_params = await self._create_simulation_parameters(
                infrastructure_type, 
                location, 
                current_conditions
            )
            
            # Run Monte Carlo simulation
            simulation_result = await self._run_monte_carlo_simulation(sim_params)
            
            # Assess solution effectiveness
            effectiveness_score = await self._assess_solution_effectiveness(solution, simulation_result)
            
            # Calculate implementation cost
            implementation_cost = await self._calculate_implementation_cost(solution, location)
            
            # Estimate timeline
            timeline_estimate = await self._estimate_implementation_timeline(solution, location)
            
            # Assess risks
            risk_assessment = await self._assess_implementation_risks(solution, location, current_conditions)
            
            # Calculate success probability
            success_probability = await self._calculate_success_probability(solution, simulation_result)
            
            # Generate alternative solutions
            alternative_solutions = await self._generate_alternative_solutions(solution, location)
            
            # Create solution simulation result
            solution_simulation = SolutionSimulation(
                solution_id=solution.get('solution_id', f"SOL_{int(time.time())}"),
                timestamp=datetime.now(timezone.utc).isoformat(),
                problem_type=solution.get('problem_type', 'unknown'),
                location=location,
                proposed_solution=solution.get('description', ''),
                simulation_parameters=sim_params,
                effectiveness_score=effectiveness_score,
                implementation_cost=implementation_cost,
                timeline_estimate=timeline_estimate,
                risk_assessment=risk_assessment,
                success_probability=success_probability,
                alternative_solutions=alternative_solutions
            )
            
            # Update statistics
            simulation_time = time.time() - start_time
            self._update_simulation_stats(simulation_time, True)
            
            # Store in history
            self.simulation_history.append(solution_simulation)
            
            self.logger.info(f"Solution simulation completed in {simulation_time:.2f}s")
            return solution_simulation
            
        except Exception as e:
            self.logger.error(f"Solution simulation failed: {e}")
            self._update_simulation_stats(time.time() - start_time, False)
            raise
    
    async def _create_simulation_parameters(self, infrastructure_type: str, 
                                          location: str, 
                                          current_conditions: Dict[str, Any]) -> SimulationParameters:
        """Create simulation parameters based on current conditions."""
        try:
            current_time = datetime.now()
            current_hour = current_time.hour
            current_day = current_time.strftime('%A')
            
            # Determine time of day
            if 7 <= current_hour <= 10:
                time_of_day = 'morning_peak'
            elif 17 <= current_hour <= 20:
                time_of_day = 'evening_peak'
            elif 10 < current_hour < 17:
                time_of_day = 'normal_hour'
            else:
                time_of_day = 'off_peak'
            
            # Determine monsoon season
            monsoon_season = current_time.month in self.city_model['monsoon_months']
            
            # Extract weather conditions
            weather_conditions = {
                'temperature': current_conditions.get('temperature', 30),
                'humidity': current_conditions.get('humidity', 70),
                'rainfall': current_conditions.get('rainfall', 0),
                'wind_speed': current_conditions.get('wind_speed', 10),
                'visibility': current_conditions.get('visibility', 10)
            }
            
            # Extract traffic conditions
            traffic_conditions = {
                'congestion_level': current_conditions.get('congestion_level', 0.5),
                'vehicle_count': current_conditions.get('vehicle_count', 1000),
                'incident_count': current_conditions.get('incident_count', 0)
            }
            
            # Check for special events
            special_events = []
            if current_conditions.get('festival_season', False):
                special_events.append('festival_season')
            if current_conditions.get('cricket_match', False):
                special_events.append('cricket_match')
            if current_conditions.get('political_rally', False):
                special_events.append('political_rally')
            
            return SimulationParameters(
                simulation_id=f"SIM_{int(time.time())}",
                timestamp=current_time.isoformat(),
                infrastructure_type=infrastructure_type,
                location=location,
                weather_conditions=weather_conditions,
                traffic_conditions=traffic_conditions,
                time_of_day=time_of_day,
                day_of_week=current_day,
                monsoon_season=monsoon_season,
                special_events=special_events
            )
            
        except Exception as e:
            self.logger.error(f"Parameter creation failed: {e}")
            raise
    
    async def _run_monte_carlo_simulation(self, params: SimulationParameters) -> SimulationResult:
        """Run Monte Carlo simulation for infrastructure assessment."""
        try:
            infrastructure_type = params.infrastructure_type
            model = self.simulation_models.get(infrastructure_type, {})
            
            # Initialize simulation arrays
            n_iterations = self.monte_carlo_params['iterations']
            failure_rates = np.zeros(n_iterations)
            lifespans = np.zeros(n_iterations)
            maintenance_frequencies = np.zeros(n_iterations)
            
            # Run Monte Carlo iterations
            for i in range(n_iterations):
                # Generate random factors
                weather_factor = self._generate_weather_factor(params.weather_conditions, model)
                traffic_factor = self._generate_traffic_factor(params.traffic_conditions, model)
                time_factor = self._generate_time_factor(params.time_of_day, model)
                location_factor = self._generate_location_factor(params.location, infrastructure_type)
                event_factor = self._generate_event_factor(params.special_events)
                
                # Calculate failure rate
                base_failure_rate = model.get('base_failure_rate', 0.1)
                total_failure_rate = base_failure_rate * weather_factor * traffic_factor * time_factor * location_factor * event_factor
                failure_rates[i] = min(total_failure_rate, 1.0)
                
                # Calculate lifespan (inverse relationship with failure rate)
                base_lifespan = 10.0  # years
                lifespan = base_lifespan * (1 - total_failure_rate)
                lifespans[i] = max(lifespan, 1.0)
                
                # Calculate maintenance frequency
                base_maintenance = 2.0  # times per year
                maintenance_frequency = base_maintenance * (1 + total_failure_rate)
                maintenance_frequencies[i] = max(maintenance_frequency, 0.5)
            
            # Calculate statistics
            success_probability = 1 - np.mean(failure_rates)
            failure_probability = np.mean(failure_rates)
            expected_lifespan = np.mean(lifespans)
            maintenance_frequency = np.mean(maintenance_frequencies)
            
            # Identify risk factors
            risk_factors = self._identify_risk_factors(params, model)
            
            # Calculate weather and traffic impact
            weather_impact = self._calculate_weather_impact(params.weather_conditions, model)
            traffic_impact = self._calculate_traffic_impact(params.traffic_conditions, model)
            
            # Estimate costs
            cost_estimate = self._estimate_infrastructure_costs(infrastructure_type, params.location, expected_lifespan)
            
            # Generate recommendations
            recommendations = self._generate_infrastructure_recommendations(params, failure_probability, risk_factors)
            
            # Calculate confidence level
            confidence_level = self._calculate_confidence_level(n_iterations, failure_rates)
            
            return SimulationResult(
                simulation_id=params.simulation_id,
                timestamp=params.timestamp,
                infrastructure_type=infrastructure_type,
                location=params.location,
                success_probability=success_probability,
                failure_probability=failure_probability,
                expected_lifespan=expected_lifespan,
                maintenance_frequency=maintenance_frequency,
                risk_factors=risk_factors,
                weather_impact=weather_impact,
                traffic_impact=traffic_impact,
                cost_estimate=cost_estimate,
                recommendations=recommendations,
                confidence_level=confidence_level
            )
            
        except Exception as e:
            self.logger.error(f"Monte Carlo simulation failed: {e}")
            raise
    
    def _generate_weather_factor(self, weather: Dict[str, Any], model: Dict[str, Any]) -> float:
        """Generate weather impact factor for simulation."""
        try:
            rainfall = weather.get('rainfall', 0)
            monsoon_multiplier = model.get('weather_multipliers', {}).get('monsoon', 1.0)
            
            if rainfall > 50:  # Heavy rain
                return model.get('weather_multipliers', {}).get('heavy_rain', 2.0)
            elif rainfall > 20:  # Normal rain
                return model.get('weather_multipliers', {}).get('normal_rain', 1.3)
            elif rainfall > 0:  # Light rain
                return 1.1
            else:  # Dry weather
                return model.get('weather_multipliers', {}).get('dry', 1.0)
                
        except Exception as e:
            self.logger.warning(f"Weather factor generation failed: {e}")
            return 1.0
    
    def _generate_traffic_factor(self, traffic: Dict[str, Any], model: Dict[str, Any]) -> float:
        """Generate traffic impact factor for simulation."""
        try:
            congestion = traffic.get('congestion_level', 0.5)
            
            if congestion > 0.8:  # Peak hour
                return model.get('traffic_multipliers', {}).get('peak_hour', 1.8)
            elif congestion > 0.4:  # Normal hour
                return model.get('traffic_multipliers', {}).get('normal_hour', 1.0)
            else:  # Off peak
                return model.get('traffic_multipliers', {}).get('off_peak', 0.7)
                
        except Exception as e:
            self.logger.warning(f"Traffic factor generation failed: {e}")
            return 1.0
    
    def _generate_time_factor(self, time_of_day: str, model: Dict[str, Any]) -> float:
        """Generate time-based impact factor for simulation."""
        try:
            time_multipliers = {
                'morning_peak': 1.5,
                'evening_peak': 1.5,
                'normal_hour': 1.0,
                'off_peak': 0.8
            }
            
            return time_multipliers.get(time_of_day, 1.0)
            
        except Exception as e:
            self.logger.warning(f"Time factor generation failed: {e}")
            return 1.0
    
    def _generate_location_factor(self, location: str, infrastructure_type: str) -> float:
        """Generate location-based impact factor for simulation."""
        try:
            # Check if location is in flood-prone areas
            if location in self.city_model['geographic_features']['flood_prone_areas']:
                if infrastructure_type in ['road', 'water']:
                    return 1.5  # Higher risk for flood-prone areas
            
            # Check if location is in high ground areas
            if location in self.city_model['geographic_features']['high_ground_areas']:
                if infrastructure_type in ['water', 'waste']:
                    return 0.8  # Lower risk for high ground areas
            
            return 1.0
            
        except Exception as e:
            self.logger.warning(f"Location factor generation failed: {e}")
            return 1.0
    
    def _generate_event_factor(self, special_events: List[str]) -> float:
        """Generate special event impact factor for simulation."""
        try:
            if not special_events:
                return 1.0
            
            event_multipliers = {
                'festival_season': 1.3,
                'cricket_match': 1.4,
                'political_rally': 1.2
            }
            
            total_multiplier = 1.0
            for event in special_events:
                total_multiplier *= event_multipliers.get(event, 1.0)
            
            return min(total_multiplier, 2.0)  # Cap at 2.0
            
        except Exception as e:
            self.logger.warning(f"Event factor generation failed: {e}")
            return 1.0
    
    def _identify_risk_factors(self, params: SimulationParameters, model: Dict[str, Any]) -> List[str]:
        """Identify risk factors based on simulation parameters."""
        try:
            risk_factors = []
            
            # Weather-related risks
            if params.monsoon_season:
                risk_factors.append('monsoon_season')
            if params.weather_conditions.get('rainfall', 0) > 20:
                risk_factors.append('heavy_rainfall')
            if params.weather_conditions.get('wind_speed', 0) > 20:
                risk_factors.append('high_winds')
            
            # Traffic-related risks
            if params.traffic_conditions.get('congestion_level', 0) > 0.8:
                risk_factors.append('peak_traffic')
            if params.traffic_conditions.get('incident_count', 0) > 0:
                risk_factors.append('traffic_incidents')
            
            # Time-related risks
            if params.time_of_day in ['morning_peak', 'evening_peak']:
                risk_factors.append('peak_hours')
            
            # Location-related risks
            if params.location in self.city_model['geographic_features']['flood_prone_areas']:
                risk_factors.append('flood_prone_area')
            
            # Special event risks
            if params.special_events:
                risk_factors.extend([f'event_{event}' for event in params.special_events])
            
            return risk_factors
            
        except Exception as e:
            self.logger.warning(f"Risk factor identification failed: {e}")
            return ['unknown_risk']
    
    def _calculate_weather_impact(self, weather: Dict[str, Any], model: Dict[str, Any]) -> float:
        """Calculate weather impact score."""
        try:
            rainfall_impact = min(weather.get('rainfall', 0) / 50.0, 1.0)
            wind_impact = min(weather.get('wind_speed', 0) / 30.0, 1.0)
            
            return (rainfall_impact + wind_impact) / 2.0
            
        except Exception as e:
            self.logger.warning(f"Weather impact calculation failed: {e}")
            return 0.5
    
    def _calculate_traffic_impact(self, traffic: Dict[str, Any], model: Dict[str, Any]) -> float:
        """Calculate traffic impact score."""
        try:
            congestion_impact = traffic.get('congestion_level', 0.5)
            incident_impact = min(traffic.get('incident_count', 0) / 5.0, 1.0)
            
            return (congestion_impact + incident_impact) / 2.0
            
        except Exception as e:
            self.logger.warning(f"Traffic impact calculation failed: {e}")
            return 0.5
    
    def _estimate_infrastructure_costs(self, infrastructure_type: str, location: str, lifespan: float) -> float:
        """Estimate infrastructure costs."""
        try:
            # Base costs per unit (in lakhs of INR)
            base_costs = {
                'road': 50,      # per km
                'water': 30,     # per km of pipeline
                'power': 100,    # per transformer
                'waste': 20,     # per collection point
                'transport': 80  # per station
            }
            
            base_cost = base_costs.get(infrastructure_type, 50)
            
            # Location multiplier
            location_multipliers = {
                'Bandra Kurla Complex': 1.5,
                'Nariman Point': 1.8,
                'Andheri': 1.2,
                'Bandra West': 1.4,
                'Juhu': 1.3
            }
            
            location_multiplier = location_multipliers.get(location, 1.0)
            
            # Lifespan adjustment
            lifespan_factor = max(0.5, min(2.0, 10.0 / lifespan))
            
            return base_cost * location_multiplier * lifespan_factor
            
        except Exception as e:
            self.logger.warning(f"Cost estimation failed: {e}")
            return 50.0
    
    def _generate_infrastructure_recommendations(self, params: SimulationParameters, 
                                               failure_probability: float, 
                                               risk_factors: List[str]) -> List[str]:
        """Generate infrastructure recommendations based on simulation results."""
        try:
            recommendations = []
            
            if failure_probability > 0.3:
                recommendations.append("Immediate infrastructure upgrade required")
                recommendations.append("Increase maintenance frequency")
                recommendations.append("Implement monitoring systems")
            
            if 'monsoon_season' in risk_factors:
                recommendations.append("Strengthen monsoon preparedness")
                recommendations.append("Implement flood protection measures")
                recommendations.append("Regular drainage system maintenance")
            
            if 'peak_traffic' in risk_factors:
                recommendations.append("Optimize traffic management systems")
                recommendations.append("Implement smart traffic signals")
                recommendations.append("Consider alternative routes")
            
            if 'flood_prone_area' in risk_factors:
                recommendations.append("Elevate critical infrastructure")
                recommendations.append("Install flood monitoring systems")
                recommendations.append("Regular flood risk assessment")
            
            if not recommendations:
                recommendations.append("Continue regular maintenance schedule")
                recommendations.append("Monitor for emerging risks")
            
            return recommendations
            
        except Exception as e:
            self.logger.warning(f"Recommendation generation failed: {e}")
            return ["Continue monitoring", "Follow standard procedures"]
    
    def _calculate_confidence_level(self, n_iterations: int, failure_rates: np.ndarray) -> float:
        """Calculate confidence level for simulation results."""
        try:
            # Calculate standard error
            std_error = np.std(failure_rates) / np.sqrt(n_iterations)
            
            # Calculate confidence interval
            confidence_interval = 1.96 * std_error  # 95% confidence
            
            # Confidence level based on precision
            if confidence_interval < 0.01:
                return 0.95
            elif confidence_interval < 0.05:
                return 0.90
            elif confidence_interval < 0.10:
                return 0.85
            else:
                return 0.80
                
        except Exception as e:
            self.logger.warning(f"Confidence level calculation failed: {e}")
            return 0.80
    
    async def _assess_solution_effectiveness(self, solution: Dict[str, Any], 
                                           simulation_result: SimulationResult) -> float:
        """Assess the effectiveness of a proposed solution."""
        try:
            # Base effectiveness score
            base_score = 0.5
            
            # Adjust based on problem severity
            if solution.get('severity') == 'critical':
                base_score += 0.2
            elif solution.get('severity') == 'high':
                base_score += 0.15
            elif solution.get('severity') == 'medium':
                base_score += 0.1
            
            # Adjust based on simulation results
            if simulation_result.success_probability > 0.8:
                base_score += 0.2
            elif simulation_result.success_probability > 0.6:
                base_score += 0.1
            
            # Adjust based on cost-effectiveness
            cost_effectiveness = simulation_result.success_probability / (simulation_result.cost_estimate / 100)
            if cost_effectiveness > 0.1:
                base_score += 0.1
            
            return min(base_score, 1.0)
            
        except Exception as e:
            self.logger.warning(f"Effectiveness assessment failed: {e}")
            return 0.5
    
    async def _calculate_implementation_cost(self, solution: Dict[str, Any], location: str) -> float:
        """Calculate implementation cost for a solution."""
        try:
            # Base implementation costs
            base_costs = {
                'road_repair': 25,
                'water_pipeline': 40,
                'power_restoration': 60,
                'waste_management': 20,
                'transport_improvement': 50
            }
            
            solution_type = solution.get('type', 'general')
            base_cost = base_costs.get(solution_type, 30)
            
            # Location multiplier
            location_multipliers = {
                'Bandra Kurla Complex': 1.6,
                'Nariman Point': 2.0,
                'Andheri': 1.3,
                'Bandra West': 1.5,
                'Juhu': 1.4
            }
            
            location_multiplier = location_multipliers.get(location, 1.0)
            
            # Complexity multiplier
            complexity = solution.get('complexity', 'medium')
            complexity_multipliers = {
                'low': 0.8,
                'medium': 1.0,
                'high': 1.5,
                'critical': 2.0
            }
            
            complexity_multiplier = complexity_multipliers.get(complexity, 1.0)
            
            return base_cost * location_multiplier * complexity_multiplier
            
        except Exception as e:
            self.logger.warning(f"Cost calculation failed: {e}")
            return 30.0
    
    async def _estimate_implementation_timeline(self, solution: Dict[str, Any], location: str) -> str:
        """Estimate implementation timeline for a solution."""
        try:
            # Base timelines
            base_timelines = {
                'road_repair': '2-4 weeks',
                'water_pipeline': '4-8 weeks',
                'power_restoration': '1-2 weeks',
                'waste_management': '1-3 weeks',
                'transport_improvement': '3-6 weeks'
            }
            
            solution_type = solution.get('type', 'general')
            base_timeline = base_timelines.get(solution_type, '2-4 weeks')
            
            # Adjust based on location complexity
            if location in ['Bandra Kurla Complex', 'Nariman Point']:
                return f"{base_timeline} (complex urban area)"
            elif location in ['Andheri', 'Bandra West']:
                return f"{base_timeline} (moderate complexity)"
            else:
                return base_timeline
                
        except Exception as e:
            self.logger.warning(f"Timeline estimation failed: {e}")
            return '2-4 weeks'
    
    async def _assess_implementation_risks(self, solution: Dict[str, Any], 
                                         location: str, 
                                         current_conditions: Dict[str, Any]) -> Dict[str, Any]:
        """Assess implementation risks for a solution."""
        try:
            risks = {}
            
            # Weather risks
            if current_conditions.get('monsoon_season', False):
                risks['weather'] = 'High - Monsoon season may delay implementation'
            elif current_conditions.get('rainfall', 0) > 10:
                risks['weather'] = 'Medium - Rainfall may affect work progress'
            else:
                risks['weather'] = 'Low - Favorable weather conditions'
            
            # Traffic risks
            if current_conditions.get('congestion_level', 0) > 0.7:
                risks['traffic'] = 'High - High traffic may impede work access'
            else:
                risks['traffic'] = 'Low - Traffic conditions favorable for work'
            
            # Resource risks
            risks['resources'] = 'Medium - Standard resource availability expected'
            
            # Coordination risks
            risks['coordination'] = 'Medium - Multiple departments may need coordination'
            
            # Overall risk assessment
            risk_levels = {'High': 3, 'Medium': 2, 'Low': 1}
            total_risk_score = sum(risk_levels.get(risk.split(' - ')[0], 2) for risk in risks.values())
            average_risk = total_risk_score / len(risks)
            
            if average_risk > 2.5:
                overall_risk = 'High'
            elif average_risk > 1.5:
                overall_risk = 'Medium'
            else:
                overall_risk = 'Low'
            
            risks['overall_assessment'] = f"{overall_risk} - {average_risk:.1f}/3.0 risk score"
            
            return risks
            
        except Exception as e:
            self.logger.warning(f"Risk assessment failed: {e}")
            return {'overall_assessment': 'Unknown - Assessment failed'}
    
    async def _calculate_success_probability(self, solution: Dict[str, Any], 
                                           simulation_result: SimulationResult) -> float:
        """Calculate success probability for a solution."""
        try:
            # Base success probability
            base_probability = 0.7
            
            # Adjust based on solution complexity
            complexity = solution.get('complexity', 'medium')
            complexity_adjustments = {
                'low': 0.1,
                'medium': 0.0,
                'high': -0.1,
                'critical': -0.2
            }
            
            base_probability += complexity_adjustments.get(complexity, 0.0)
            
            # Adjust based on simulation results
            if simulation_result.success_probability > 0.8:
                base_probability += 0.15
            elif simulation_result.success_probability > 0.6:
                base_probability += 0.1
            
            # Adjust based on historical success rates (placeholder)
            historical_adjustment = 0.05
            base_probability += historical_adjustment
            
            return max(0.1, min(0.95, base_probability))
            
        except Exception as e:
            self.logger.warning(f"Success probability calculation failed: {e}")
            return 0.7
    
    async def _generate_alternative_solutions(self, solution: Dict[str, Any], location: str) -> List[str]:
        """Generate alternative solutions for the problem."""
        try:
            alternatives = []
            problem_type = solution.get('problem_type', 'general')
            
            if problem_type == 'road':
                alternatives.extend([
                    'Temporary patch repair for immediate relief',
                    'Complete road reconstruction for long-term solution',
                    'Traffic diversion to reduce load on damaged section',
                    'Smart road monitoring system installation'
                ])
            elif problem_type == 'water':
                alternatives.extend([
                    'Emergency water tanker deployment',
                    'Temporary pipeline bypass installation',
                    'Water quality treatment system upgrade',
                    'Smart water monitoring network deployment'
                ])
            elif problem_type == 'power':
                alternatives.extend([
                    'Backup generator installation',
                    'Grid infrastructure upgrade',
                    'Smart meter deployment for load management',
                    'Renewable energy integration'
                ])
            elif problem_type == 'waste':
                alternatives.extend([
                    'Additional collection vehicle deployment',
                    'Smart bin system installation',
                    'Waste processing facility upgrade',
                    'Recycling program implementation'
                ])
            elif problem_type == 'transport':
                alternatives.extend([
                    'Backup transport service deployment',
                    'Smart traffic management system',
                    'Public transport infrastructure upgrade',
                    'Alternative route optimization'
                ])
            else:
                alternatives.extend([
                    'Immediate response team deployment',
                    'Comprehensive infrastructure assessment',
                    'Preventive maintenance program implementation',
                    'Smart monitoring system installation'
                ])
            
            return alternatives[:4]  # Return top 4 alternatives
            
        except Exception as e:
            self.logger.warning(f"Alternative solution generation failed: {e}")
            return ['Investigate further', 'Implement standard procedures']
    
    def _update_simulation_stats(self, simulation_time: float, success: bool):
        """Update simulation statistics."""
        self.simulation_stats['total_simulations'] += 1
        
        if success:
            self.simulation_stats['successful_simulations'] += 1
        else:
            self.simulation_stats['failed_simulations'] += 1
        
        self.simulation_stats['last_simulation_time'] = datetime.now(timezone.utc).isoformat()
        self.simulation_stats['processing_times'].append(simulation_time)
        
        # Keep only last 100 processing times
        if len(self.simulation_stats['processing_times']) > 100:
            self.simulation_stats['processing_times'] = self.simulation_stats['processing_times'][-100:]
        
        # Update average simulation time
        self.simulation_stats['average_simulation_time'] = np.mean(self.simulation_stats['processing_times'])
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get the current status of the simulation engine."""
        return {
            'status': 'operational',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'city_model_loaded': True,
            'simulation_models': len(self.simulation_models),
            'monte_carlo_params': self.monte_carlo_params,
            'simulation_stats': self.simulation_stats,
            'simulation_history_size': len(self.simulation_history),
            'system_health': {
                'total_simulations': self.simulation_stats['total_simulations'],
                'success_rate': self.simulation_stats['successful_simulations'] / max(self.simulation_stats['total_simulations'], 1),
                'average_simulation_time': self.simulation_stats['average_simulation_time']
            }
        }
    
    async def cleanup(self):
        """Cleanup resources."""
        try:
            if self.redis_client:
                self.redis_client.close()
            
            self.executor.shutdown(wait=True)
            
            self.logger.info("LiveSimulationEngine cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")

# Example usage
async def main():
    """Example usage of the simulation engine."""
    engine = LiveSimulationEngine()
    
    try:
        # Initialize the engine
        if await engine.initialize():
            print("✅ Simulation Engine initialized successfully")
            
            # Sample solution for testing
            sample_solution = {
                'solution_id': 'SOL_001',
                'type': 'road_repair',
                'problem_type': 'road',
                'description': 'Smart pothole repair system with AI monitoring',
                'complexity': 'high',
                'severity': 'high'
            }
            
            # Sample current conditions
            current_conditions = {
                'temperature': 28,
                'humidity': 75,
                'rainfall': 15,
                'wind_speed': 12,
                'visibility': 8,
                'congestion_level': 0.8,
                'vehicle_count': 2500,
                'incident_count': 2,
                'monsoon_season': True,
                'festival_season': False,
                'cricket_match': False,
                'political_rally': False
            }
            
            # Run simulation
            result = await engine.simulate_solution_live(
                sample_solution, 
                'Bandra Kurla Complex', 
                current_conditions
            )
            
            print(f"🔍 Solution simulation completed:")
            print(f"  - Effectiveness: {result.effectiveness_score:.2f}")
            print(f"  - Cost: ₹{result.implementation_cost:.1f} lakhs")
            print(f"  - Timeline: {result.timeline_estimate}")
            print(f"  - Success Probability: {result.success_probability:.2f}")
            
            # Get system status
            status = engine.get_system_status()
            print(f"📊 System status: {status['status']}")
        
        else:
            print("❌ Simulation Engine initialization failed")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        await engine.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
