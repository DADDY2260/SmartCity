"""
Historical Data Collector for ML Model Training
===============================================

Collects and prepares historical data from various sources for training ML models.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional, Tuple
import json
import logging
from dataclasses import dataclass, field
import asyncio

logger = logging.getLogger(__name__)

@dataclass
class TrainingDataPoint:
    """Single data point for ML training."""
    features: Dict[str, Any]
    label: Any
    timestamp: datetime
    source: str
    metadata: Dict[str, Any] = field(default_factory=dict)

class HistoricalDataCollector:
    """
    Collects historical data from various sources for ML model training.
    
    Features:
    - Aggregates data from problems, solutions, complaints, weather, traffic
    - Feature engineering for ML models
    - Data validation and cleaning
    - Export for training pipelines
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the historical data collector.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.data_dir = Path(config.get("data_dir", "data/historical"))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.training_data: List[TrainingDataPoint] = []
        
        logger.info("HistoricalDataCollector initialized")
    
    async def collect_problem_data(self, days_back: int = 365) -> pd.DataFrame:
        """
        Collect historical problem data from data pipeline.
        
        Args:
            days_back: Number of days to look back (not used directly, data pipeline handles this)
            
        Returns:
            DataFrame with historical problems
        """
        logger.info(f"Collecting problem data for last {days_back} days...")
        
        # Use the historical data pipeline to collect from files and live system
        # Note: We skip database collection to avoid circular dependencies
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent.parent))
        
        from ml.historical_data_pipeline import HistoricalDataPipeline
        
        pipeline_instance = HistoricalDataPipeline(self.config)
        
        # Collect directly from files and live system (skip database to avoid recursion)
        file_data = await pipeline_instance.collect_from_files()
        live_data = await pipeline_instance.collect_from_live_system()
        
        # Combine data from files and live system
        all_problems = pd.concat([
            file_data['problems'],
            live_data['problems']
        ], ignore_index=True) if not file_data['problems'].empty or not live_data['problems'].empty else pd.DataFrame()
        
        # Remove duplicates based on source_id and timestamp
        if not all_problems.empty:
            all_problems = all_problems.drop_duplicates(
                subset=['source_id', 'timestamp'] if 'source_id' in all_problems.columns and 'timestamp' in all_problems.columns else [],
                keep='first'
            )
        
        problems_df = all_problems
        
        # If we have problems, enhance with additional features
        if not problems_df.empty:
            # Add time-based features
            if 'timestamp' in problems_df.columns:
                problems_df['timestamp'] = pd.to_datetime(problems_df['timestamp'], errors='coerce')
                problems_df['hour'] = problems_df['timestamp'].dt.hour
                problems_df['hour_of_day'] = problems_df['hour']
                problems_df['day_of_week'] = problems_df['timestamp'].dt.dayofweek
                problems_df['month'] = problems_df['timestamp'].dt.month
                problems_df['is_weekend'] = problems_df['day_of_week'].isin([5, 6]).astype(int)
            
            # Add default values for missing features
            if 'weather_temp' not in problems_df.columns:
                problems_df['weather_temp'] = 28.0  # Default Mumbai temp
            if 'weather_rainfall' not in problems_df.columns:
                problems_df['weather_rainfall'] = 0.0
            if 'traffic_level' not in problems_df.columns:
                problems_df['traffic_level'] = 0.5
            
            # Calculate area problem frequency (simplified)
            if 'location' in problems_df.columns:
                location_counts = problems_df['location'].value_counts().to_dict()
                problems_df['area_problem_frequency'] = problems_df['location'].map(location_counts).fillna(1)
            else:
                problems_df['area_problem_frequency'] = 1
            
            # Calculate days since last problem (simplified - would need proper grouping)
            problems_df['days_since_last_problem'] = 0  # Placeholder
        
        logger.info(f"Collected {len(problems_df)} problem data points")
        return problems_df
    
    async def collect_solution_data(self, days_back: int = 365) -> pd.DataFrame:
        """
        Collect historical solution data with effectiveness metrics.
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            DataFrame with historical solutions and outcomes
        """
        logger.info(f"Collecting solution data for last {days_back} days...")
        
        from ml.historical_data_pipeline import HistoricalDataPipeline
        
        # Collect from historical data pipeline
        pipeline = HistoricalDataPipeline(self.config)
        file_data = await pipeline.collect_from_files()
        solutions_df = file_data.get('solutions', pd.DataFrame())
        
        # Also try to collect from live system if available
        try:
            live_data = await pipeline.collect_from_live_system()
            live_solutions = live_data.get('solutions', pd.DataFrame())
            if not live_solutions.empty:
                if solutions_df.empty:
                    solutions_df = live_solutions
                else:
                    solutions_df = pd.concat([solutions_df, live_solutions], ignore_index=True)
        except Exception as e:
            logger.debug(f"Could not collect from live system: {e}")
        
        # If we have solution data, process it
        if not solutions_df.empty:
            # Standardize column names
            solution_data = []
            for _, row in solutions_df.iterrows():
                solution_dict = row.to_dict()
                
                # Extract solution type
                solution_type = solution_dict.get('type') or solution_dict.get('solution_type') or 'unknown'
                
                # Extract problem type
                problem_type = solution_dict.get('problem_type') or solution_dict.get('category') or 'unknown'
                
                # Extract cost
                cost = solution_dict.get('estimated_cost') or solution_dict.get('cost') or solution_dict.get('budget', 0)
                if isinstance(cost, str):
                    # Try to extract number from string
                    import re
                    numbers = re.findall(r'\d+', cost.replace(',', ''))
                    cost = float(numbers[0]) if numbers else 0
                cost = float(cost) if cost else 0
                
                # Extract timeline/implementation days
                timeline = solution_dict.get('timeline') or solution_dict.get('implementation_days') or solution_dict.get('duration', 0)
                if isinstance(timeline, str):
                    # Try to extract days from string like "30 days" or "2 weeks"
                    import re
                    timeline_str = timeline.lower()
                    numbers = re.findall(r'\d+', timeline)
                    timeline = float(numbers[0]) if numbers else 0
                    if 'week' in timeline_str:
                        timeline = timeline * 7
                implementation_days = float(timeline) if timeline else 0
                
                # Extract timestamp
                timestamp = solution_dict.get('timestamp') or solution_dict.get('created_at') or datetime.now(timezone.utc)
                if isinstance(timestamp, str):
                    try:
                        from dateutil.parser import parse
                        timestamp = parse(timestamp)
                    except:
                        timestamp = datetime.now(timezone.utc)
                
                # Calculate success rate (placeholder - would need actual outcome data)
                success_rate = solution_dict.get('success_rate', 0.7)  # Default 70% success
                
                # Calculate resolution time (placeholder)
                resolution_time_hours = solution_dict.get('resolution_time_hours', implementation_days * 24)
                
                # Recurrence (placeholder - would need historical tracking)
                recurrence_within_30_days = solution_dict.get('recurrence_within_30_days', 0)
                
                solution_data.append({
                    'timestamp': timestamp,
                    'solution_type': solution_type,
                    'problem_type': problem_type,
                    'cost': cost,
                    'implementation_days': implementation_days,
                    'success_rate': success_rate,
                    'resolution_time_hours': resolution_time_hours,
                    'recurrence_within_30_days': recurrence_within_30_days
                })
            
            df = pd.DataFrame(solution_data)
        else:
            # Return empty DataFrame with correct structure
            df = pd.DataFrame({
                'timestamp': [],
                'solution_type': [],
                'problem_type': [],
                'cost': [],
                'implementation_days': [],
                'success_rate': [],
                'resolution_time_hours': [],
                'recurrence_within_30_days': []
            })
        
        logger.info(f"Collected {len(df)} solution data points")
        return df
    
    async def collect_maintenance_data(self, days_back: int = 365) -> pd.DataFrame:
        """
        Collect historical maintenance records.
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            DataFrame with maintenance history
        """
        logger.info(f"Collecting maintenance data for last {days_back} days...")
        
        from ml.historical_data_pipeline import HistoricalDataPipeline
        
        # Collect from historical data pipeline
        pipeline = HistoricalDataPipeline(self.config)
        file_data = await pipeline.collect_from_files()
        maintenance_df = file_data.get('maintenance', pd.DataFrame())
        
        # Also try to collect from live system if available
        try:
            live_data = await pipeline.collect_from_live_system()
            live_maintenance = live_data.get('maintenance', pd.DataFrame())
            if not live_maintenance.empty:
                if maintenance_df.empty:
                    maintenance_df = live_maintenance
                else:
                    maintenance_df = pd.concat([maintenance_df, live_maintenance], ignore_index=True)
        except Exception as e:
            logger.debug(f"Could not collect maintenance from live system: {e}")
        
        # If we have maintenance data, process it
        if not maintenance_df.empty:
            # Standardize column names
            maintenance_data = []
            for _, row in maintenance_df.iterrows():
                maint_dict = row.to_dict()
                
                # Extract maintenance type
                maintenance_type = maint_dict.get('maintenance_type') or maint_dict.get('type') or 'routine'
                
                # Extract component
                component = maint_dict.get('component') or maint_dict.get('infrastructure_type') or 'unknown'
                
                # Extract cost
                cost = maint_dict.get('cost') or maint_dict.get('estimated_cost', 0)
                if isinstance(cost, str):
                    import re
                    numbers = re.findall(r'\d+', cost.replace(',', ''))
                    cost = float(numbers[0]) if numbers else 0
                cost = float(cost) if cost else 0
                
                # Extract duration
                duration = maint_dict.get('duration_hours') or maint_dict.get('duration', 0)
                if isinstance(duration, str):
                    import re
                    numbers = re.findall(r'\d+', duration)
                    duration = float(numbers[0]) if numbers else 0
                duration_hours = float(duration) if duration else 0
                
                # Extract timestamp
                timestamp = maint_dict.get('timestamp') or maint_dict.get('created_at') or datetime.now(timezone.utc)
                if isinstance(timestamp, str):
                    try:
                        from dateutil.parser import parse
                        timestamp = parse(timestamp)
                    except:
                        timestamp = datetime.now(timezone.utc)
                
                # Calculate days since last maintenance (placeholder)
                days_since_last_maintenance = maint_dict.get('days_since_last_maintenance', 0)
                
                # Failure within 30 days (placeholder)
                failure_within_30_days = maint_dict.get('failure_within_30_days', 0)
                
                maintenance_data.append({
                    'timestamp': timestamp,
                    'maintenance_type': maintenance_type,
                    'component': component,
                    'cost': cost,
                    'duration_hours': duration_hours,
                    'days_since_last_maintenance': days_since_last_maintenance,
                    'failure_within_30_days': failure_within_30_days
                })
            
            df = pd.DataFrame(maintenance_data)
        else:
            # Return empty DataFrame with correct structure
            df = pd.DataFrame({
                'timestamp': [],
                'maintenance_type': [],
                'component': [],
                'cost': [],
                'duration_hours': [],
                'days_since_last_maintenance': [],
                'failure_within_30_days': []
            })
        
        logger.info(f"Collected {len(df)} maintenance data points")
        return df
    
    async def collect_all_training_data(self) -> Dict[str, pd.DataFrame]:
        """
        Collect all historical data for training.
        
        Returns:
            Dictionary with different data types
        """
        logger.info("Collecting all historical training data...")
        
        problems_df = await self.collect_problem_data()
        solutions_df = await self.collect_solution_data()
        maintenance_df = await self.collect_maintenance_data()
        
        return {
            'problems': problems_df,
            'solutions': solutions_df,
            'maintenance': maintenance_df
        }
    
    def engineer_features(self, df: pd.DataFrame, data_type: str) -> pd.DataFrame:
        """
        Engineer features for ML models.
        
        Args:
            df: Input dataframe
            data_type: Type of data ('problems', 'solutions', 'maintenance')
            
        Returns:
            DataFrame with engineered features
        """
        logger.info(f"Engineering features for {data_type} data...")
        
        df = df.copy()
        
        if data_type == 'problems':
            # Time-based features
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df['hour'] = df['timestamp'].dt.hour
                df['day_of_week'] = df['timestamp'].dt.dayofweek
                df['month'] = df['timestamp'].dt.month
                df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
            
            # Location-based features
            if 'location_lat' in df.columns and 'location_lng' in df.columns:
                # Distance from city center
                city_center_lat, city_center_lng = 19.0760, 72.8777
                df['distance_from_center'] = np.sqrt(
                    (df['location_lat'] - city_center_lat)**2 + 
                    (df['location_lng'] - city_center_lng)**2
                )
            
            # Categorical encoding
            if 'problem_type' in df.columns:
                df = pd.get_dummies(df, columns=['problem_type'], prefix='problem_type')
            if 'severity' in df.columns:
                severity_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
                df['severity_encoded'] = df['severity'].map(severity_map).fillna(2)
        
        elif data_type == 'solutions':
            # Cost normalization
            if 'cost' in df.columns:
                df['cost_log'] = np.log1p(df['cost'])
                df['cost_normalized'] = (df['cost'] - df['cost'].mean()) / df['cost'].std()
            
            # Time-based features
            if 'implementation_days' in df.columns:
                df['implementation_days_log'] = np.log1p(df['implementation_days'])
        
        elif data_type == 'maintenance':
            # Maintenance frequency features
            if 'days_since_last_maintenance' in df.columns:
                df['maintenance_frequency'] = 1 / (df['days_since_last_maintenance'] + 1)
        
        logger.info(f"Feature engineering complete. Shape: {df.shape}")
        return df
    
    async def save_training_data(self, data: Dict[str, pd.DataFrame], filename: str = None):
        """
        Save training data to disk.
        
        Args:
            data: Dictionary of dataframes
            filename: Optional custom filename
        """
        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"training_data_{timestamp}.json"
        
        filepath = self.data_dir / filename
        
        # Convert dataframes to JSON-serializable format
        serializable_data = {}
        for key, df in data.items():
            serializable_data[key] = df.to_dict('records')
        
        with open(filepath, 'w') as f:
            json.dump(serializable_data, f, default=str)
        
        logger.info(f"Saved training data to {filepath}")
        return filepath
    
    def load_latest_training_data(self) -> Optional[Dict[str, pd.DataFrame]]:
        """
        Load the most recent training data from disk.
        
        Returns:
            Dictionary of dataframes or None if no data found
        """
        try:
            # Find all training data files
            training_files = list(self.data_dir.glob("training_data_*.json"))
            
            if not training_files:
                logger.warning("No training data files found")
                return None
            
            # Get the most recent file
            latest_file = max(training_files, key=lambda p: p.stat().st_mtime)
            logger.info(f"Loading training data from {latest_file}")
            
            # Load JSON data
            with open(latest_file, 'r') as f:
                data = json.load(f)
            
            # Convert back to dataframes
            result = {}
            for key, records in data.items():
                if records:
                    result[key] = pd.DataFrame(records)
                else:
                    result[key] = pd.DataFrame()
            
            logger.info(f"Loaded training data: {len(result.get('problems', []))} problems, "
                       f"{len(result.get('solutions', []))} solutions, "
                       f"{len(result.get('maintenance', []))} maintenance records")
            
            return result
            
        except Exception as e:
            logger.error(f"Error loading training data: {e}")
            return None

