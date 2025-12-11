"""
Historical Data Collection Pipeline
===================================

Automated pipeline to collect historical data from various sources:
- Database queries for past problems
- Solution outcomes tracking
- Maintenance records
- Weather and traffic historical data
"""

import asyncio
import logging
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
import pandas as pd
import json
import time

from ml.training_data_collector import HistoricalDataCollector

logger = logging.getLogger(__name__)

class HistoricalDataPipeline:
    """
    Automated pipeline for collecting historical data for ML training.
    
    Features:
    - Scheduled data collection
    - Multiple data source integration
    - Data validation and cleaning
    - Automatic feature engineering
    - Export for training
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize historical data pipeline.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.data_collector = HistoricalDataCollector(config)
        self.collection_interval = config.get("collection_interval_hours", 24)
        self.data_dir = Path(config.get("data_dir", "data/historical"))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("HistoricalDataPipeline initialized")
    
    async def collect_from_database(self, days_back: int = 365) -> Dict[str, pd.DataFrame]:
        """
        Collect historical data from database.
        
        NOTE: This method is a placeholder for future database integration.
        Currently, we collect from files and live system instead to avoid circular dependencies.
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            Dictionary of dataframes with historical data
        """
        logger.debug(f"Database collection placeholder (last {days_back} days)...")
        
        # Return empty dataframes - actual database collection would go here
        # This prevents circular dependency: 
        # - Pipeline.collect_from_database() -> data_collector.collect_problem_data()
        # - data_collector.collect_problem_data() -> Pipeline.collect_all_sources()
        # - Pipeline.collect_all_sources() -> Pipeline.collect_from_database() [RECURSION!]
        return {
            'problems': pd.DataFrame(),
            'solutions': pd.DataFrame(),
            'maintenance': pd.DataFrame()
        }
    
    async def collect_from_files(self, data_dir: str = None) -> Dict[str, pd.DataFrame]:
        """
        Collect historical data from existing data collector files.
        
        Args:
            data_dir: Directory containing data files (defaults to project root/data)
            
        Returns:
            Dictionary of dataframes
        """
        # Use project root/data if not specified
        if data_dir is None:
            # Get project root (parent of ml directory)
            project_root = Path(__file__).parent.parent
            data_dir = str(project_root / "data")
        
        logger.info(f"Collecting historical data from files in {data_dir}...")
        
        data_path = Path(data_dir)
        if not data_path.is_absolute():
            # Make it relative to project root
            project_root = Path(__file__).parent.parent
            data_path = project_root / data_dir
        problems_data = []
        solutions_data = []
        maintenance_data = []
        
        try:
            # 1. Collect from social media (complaints/posts)
            social_media_path = data_path / "social_media"
            if social_media_path.exists():
                # Check processed_data directory
                processed_path = social_media_path / "processed_data"
                if processed_path.exists():
                    for file_path in list(processed_path.glob("*.json"))[:200]:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    for item in data:
                                        # Convert social media post to problem format
                                        problem = self._convert_social_post_to_problem(item)
                                        if problem:
                                            problems_data.append(problem)
                                elif isinstance(data, dict):
                                    problem = self._convert_social_post_to_problem(data)
                                    if problem:
                                        problems_data.append(problem)
                        except Exception as e:
                            logger.debug(f"Could not read {file_path}: {e}")
                
                # Check raw_data directory
                raw_path = social_media_path / "raw_data"
                if raw_path.exists():
                    for file_path in list(raw_path.glob("*.json"))[:200]:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    for item in data:
                                        problem = self._convert_social_post_to_problem(item)
                                        if problem:
                                            problems_data.append(problem)
                                elif isinstance(data, dict):
                                    problem = self._convert_social_post_to_problem(data)
                                    if problem:
                                        problems_data.append(problem)
                        except Exception as e:
                            logger.debug(f"Could not read {file_path}: {e}")
            
            # 2. Collect from visual data (damage detections)
            visual_path = data_path / "visual"
            if visual_path.exists():
                processed_images_path = visual_path / "processed_images"
                if processed_images_path.exists():
                    for file_path in list(processed_images_path.glob("*.json"))[:200]:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    for item in data:
                                        problem = self._convert_visual_data_to_problem(item)
                                        if problem:
                                            problems_data.append(problem)
                                elif isinstance(data, dict):
                                    problem = self._convert_visual_data_to_problem(data)
                                    if problem:
                                        problems_data.append(problem)
                        except Exception as e:
                            logger.debug(f"Could not read {file_path}: {e}")
                
                # Check damage_detection directory
                damage_path = visual_path / "damage_detection"
                if damage_path.exists():
                    for file_path in list(damage_path.glob("*.json"))[:200]:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    for item in data:
                                        problem = self._convert_visual_data_to_problem(item)
                                        if problem:
                                            problems_data.append(problem)
                                elif isinstance(data, dict):
                                    problem = self._convert_visual_data_to_problem(data)
                                    if problem:
                                        problems_data.append(problem)
                        except Exception as e:
                            logger.debug(f"Could not read {file_path}: {e}")
            
            # 3. Collect from government data (complaints)
            gov_path = data_path / "government"
            if gov_path.exists():
                complaints_path = gov_path / "complaints"
                if complaints_path.exists():
                    for file_path in list(complaints_path.glob("*.json"))[:200]:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    for item in data:
                                        problem = self._convert_gov_complaint_to_problem(item)
                                        if problem:
                                            problems_data.append(problem)
                                elif isinstance(data, dict):
                                    problem = self._convert_gov_complaint_to_problem(data)
                                    if problem:
                                        problems_data.append(problem)
                        except Exception as e:
                            logger.debug(f"Could not read {file_path}: {e}")
            
            # 4. Collect from solutions directory
            solutions_path = data_path / "solutions"
            logger.debug(f"Checking solutions path: {solutions_path} (exists: {solutions_path.exists()})")
            if solutions_path.exists():
                solution_files = list(solutions_path.glob("solution*.json"))
                logger.info(f"Found {len(solution_files)} solution files in {solutions_path}")
                for file_path in solution_files[:100]:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            if isinstance(data, list):
                                solutions_data.extend(data)
                                logger.debug(f"Loaded {len(data)} solutions from {file_path.name}")
                            elif isinstance(data, dict):
                                solutions_data.append(data)
                                logger.debug(f"Loaded 1 solution from {file_path.name}")
                    except Exception as e:
                        logger.warning(f"Could not read {file_path}: {e}")
            else:
                logger.debug(f"Solutions directory does not exist: {solutions_path}")
            
            # Also check exports directories for solutions
            export_dirs = [
                data_path / "social_media" / "exports",
                data_path / "visual" / "exports"
            ]
            
            for export_dir in export_dirs:
                if export_dir.exists():
                    for file_path in list(export_dir.glob("*solution*.json"))[:50]:
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                if isinstance(data, list):
                                    solutions_data.extend(data)
                                elif isinstance(data, dict):
                                    solutions_data.append(data)
                        except Exception as e:
                            logger.debug(f"Could not read {file_path}: {e}")
            
            # 5. Collect from maintenance directory
            maintenance_path = data_path / "maintenance"
            if maintenance_path.exists():
                for file_path in list(maintenance_path.glob("maintenance*.json"))[:100]:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            if isinstance(data, list):
                                maintenance_data.extend(data)
                            elif isinstance(data, dict):
                                maintenance_data.append(data)
                    except Exception as e:
                        logger.debug(f"Could not read {file_path}: {e}")
            
            # Convert to DataFrames
            problems_df = pd.DataFrame(problems_data) if problems_data else pd.DataFrame()
            solutions_df = pd.DataFrame(solutions_data) if solutions_data else pd.DataFrame()
            maintenance_df = pd.DataFrame(maintenance_data) if maintenance_data else pd.DataFrame()
            
            logger.info(f"Collected {len(problems_df)} problems, {len(solutions_df)} solutions, {len(maintenance_df)} maintenance records from files")
            if len(solutions_df) == 0 and len(solutions_data) > 0:
                logger.warning(f"Found {len(solutions_data)} solution records but DataFrame is empty - check data format")
            elif len(solutions_data) > 0:
                logger.info(f"Successfully converted {len(solutions_data)} solution records to DataFrame")
            
            return {
                'problems': problems_df,
                'solutions': solutions_df,
                'maintenance': maintenance_df
            }
            
        except Exception as e:
            logger.error(f"Error collecting from files: {e}")
            import traceback
            traceback.print_exc()
            return {
                'problems': pd.DataFrame(),
                'solutions': pd.DataFrame(),
                'maintenance': pd.DataFrame()
            }
    
    def _convert_social_post_to_problem(self, post: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Convert social media post to problem format for training.
        
        Args:
            post: Social media post dictionary
            
        Returns:
            Problem dictionary or None
        """
        try:
            # Extract relevant fields
            content = post.get('content') or post.get('text') or post.get('description', '')
            if not content or len(content) < 10:
                return None
            
            # Parse timestamp
            timestamp = post.get('timestamp')
            if isinstance(timestamp, str):
                from dateutil.parser import parse
                try:
                    timestamp = parse(timestamp)
                except:
                    timestamp = datetime.now(timezone.utc)
            elif not timestamp:
                timestamp = datetime.now(timezone.utc)
            
            # Extract location
            location = post.get('location')
            location_name = 'Mumbai'
            location_lat = 19.0760
            location_lng = 72.8777
            
            if isinstance(location, dict):
                location_lat = location.get('lat', location.get('latitude', 19.0760))
                location_lng = location.get('lng', location.get('longitude', 72.8777))
            elif isinstance(location, str):
                location_name = location
            
            # Extract sentiment
            sentiment_score = post.get('sentiment_score', 0.0)
            if isinstance(sentiment_score, str):
                try:
                    sentiment_score = float(sentiment_score)
                except:
                    sentiment_score = 0.0
            
            # Determine severity from sentiment
            if sentiment_score < -0.6:
                severity = 'high'
            elif sentiment_score < -0.3:
                severity = 'medium'
            else:
                severity = 'low'
            
            # Classify problem type from content
            content_lower = content.lower()
            if any(word in content_lower for word in ['pothole', 'hole', 'cavity']):
                problem_type = 'Road Infrastructure'
            elif any(word in content_lower for word in ['water', 'leak', 'supply', 'drainage']):
                problem_type = 'Water Supply'
            elif any(word in content_lower for word in ['power', 'electricity', 'outage']):
                problem_type = 'Power Grid'
            elif any(word in content_lower for word in ['traffic', 'jam', 'congestion']):
                problem_type = 'Traffic Management'
            else:
                problem_type = 'Other'
            
            return {
                'timestamp': timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
                'location': location_name,
                'location_lat': float(location_lat),
                'location_lng': float(location_lng),
                'problem_type': problem_type,
                'description': content[:500],  # Limit description length
                'severity': severity,
                'sentiment_score': float(sentiment_score),
                'source': 'social_media',
                'source_id': post.get('post_id', post.get('id', '')),
                'platform': post.get('platform', 'unknown')
            }
        except Exception as e:
            logger.debug(f"Error converting social post to problem: {e}")
            return None
    
    def _convert_visual_data_to_problem(self, visual_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Convert visual data (damage detection) to problem format.
        
        Args:
            visual_data: Visual data dictionary
            
        Returns:
            Problem dictionary or None
        """
        try:
            # Check if damage was detected
            damage_detected = visual_data.get('damage_detected') or visual_data.get('damage_detection')
            if not damage_detected or (isinstance(damage_detected, dict) and not damage_detected):
                return None
            
            # Parse timestamp
            timestamp = visual_data.get('timestamp')
            if isinstance(timestamp, str):
                from dateutil.parser import parse
                try:
                    timestamp = parse(timestamp)
                except:
                    timestamp = datetime.now(timezone.utc)
            elif not timestamp:
                timestamp = datetime.now(timezone.utc)
            
            # Extract location
            location = visual_data.get('location', {})
            location_lat = location.get('lat', location.get('latitude', 19.0760)) if isinstance(location, dict) else 19.0760
            location_lng = location.get('lng', location.get('longitude', 72.8777)) if isinstance(location, dict) else 72.8777
            
            # Extract damage information
            if isinstance(damage_detected, dict):
                damage_type = damage_detected.get('type', damage_detected.get('damage_type', 'Road Infrastructure'))
                severity = damage_detected.get('severity', 'medium')
                confidence = damage_detected.get('confidence', damage_detected.get('confidence_score', 0.7))
            else:
                damage_type = 'Road Infrastructure'
                severity = 'medium'
                confidence = 0.7
            
            return {
                'timestamp': timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
                'location': 'Mumbai',
                'location_lat': float(location_lat),
                'location_lng': float(location_lng),
                'problem_type': damage_type,
                'description': f"Damage detected: {damage_type}",
                'severity': severity.lower() if isinstance(severity, str) else 'medium',
                'ai_confidence': float(confidence),
                'source': 'visual_data',
                'source_id': visual_data.get('entry_id', visual_data.get('id', '')),
                'detection_method': 'computer_vision'
            }
        except Exception as e:
            logger.debug(f"Error converting visual data to problem: {e}")
            return None
    
    def _convert_gov_complaint_to_problem(self, complaint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Convert government complaint to problem format.
        
        Args:
            complaint: Government complaint dictionary
            
        Returns:
            Problem dictionary or None
        """
        try:
            description = complaint.get('description', complaint.get('text', ''))
            if not description:
                return None
            
            # Parse timestamp
            timestamp = complaint.get('submitted_date') or complaint.get('timestamp')
            if isinstance(timestamp, str):
                from dateutil.parser import parse
                try:
                    timestamp = parse(timestamp)
                except:
                    timestamp = datetime.now(timezone.utc)
            elif not timestamp:
                timestamp = datetime.now(timezone.utc)
            
            # Extract location
            location = complaint.get('location', 'Mumbai')
            coordinates = complaint.get('coordinates')
            if coordinates:
                if isinstance(coordinates, (list, tuple)) and len(coordinates) >= 2:
                    location_lat, location_lng = float(coordinates[0]), float(coordinates[1])
                elif isinstance(coordinates, dict):
                    location_lat = coordinates.get('lat', coordinates.get('latitude', 19.0760))
                    location_lng = coordinates.get('lng', coordinates.get('longitude', 72.8777))
                else:
                    location_lat, location_lng = 19.0760, 72.8777
            else:
                location_lat, location_lng = 19.0760, 72.8777
            
            # Extract priority/severity
            priority = complaint.get('priority', complaint.get('severity', 'medium'))
            if isinstance(priority, str):
                severity = priority.lower()
            else:
                severity = 'medium'
            
            return {
                'timestamp': timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
                'location': location if isinstance(location, str) else 'Mumbai',
                'location_lat': float(location_lat),
                'location_lng': float(location_lng),
                'problem_type': complaint.get('type', 'Other'),
                'description': description[:500],
                'severity': severity,
                'source': 'government',
                'source_id': complaint.get('complaint_id', complaint.get('id', '')),
                'status': complaint.get('status', 'pending')
            }
        except Exception as e:
            logger.debug(f"Error converting gov complaint to problem: {e}")
            return None
    
    async def collect_from_live_system(self) -> Dict[str, pd.DataFrame]:
        """
        Collect recent data from live system cycles and real-time monitor.
        
        Returns:
            Dictionary of dataframes with recent data
        """
        logger.info("Collecting recent data from live system...")
        
        problems_data = []
        solutions_data = []
        
        try:
            # Try to import and use real_time_monitor
            import sys
            from pathlib import Path
            sys.path.insert(0, str(Path(__file__).parent.parent))
            
            try:
                from real_time_monitor import RealTimeInfrastructureMonitor
                
                # Initialize monitor
                monitor = RealTimeInfrastructureMonitor()
                await monitor.initialize()
                
                # Collect current data
                current_data = await monitor.collect_all_data()
                
                # Extract complaints from mumbai_complaints
                if 'mumbai_complaints' in current_data:
                    complaints_data = current_data['mumbai_complaints']
                    if isinstance(complaints_data, dict) and 'data' in complaints_data:
                        complaints = complaints_data['data']
                        for complaint in complaints:
                            problem = self._convert_complaint_to_problem(complaint)
                            if problem:
                                problems_data.append(problem)
                
                await monitor.cleanup()
                logger.info(f"Collected {len(problems_data)} problems from live system")
                
            except ImportError as e:
                logger.warning(f"Could not import real_time_monitor: {e}")
            except Exception as e:
                logger.warning(f"Error collecting from live system: {e}")
            
            # Also try to get data from live_system cycles if available
            try:
                from live_system import LiveInfrastructureSystem
                # Try to get solutions from live system if it's running
                # Note: This would require the live system to be running
                # We can check if there's a way to access latest_solutions
                # For now, we'll collect from the monitor which is more reliable
                logger.debug("Live system cycle data collection skipped (requires active system)")
            except ImportError:
                pass
            
        except RecursionError as e:
            logger.warning(f"Recursion detected in live system collection (likely circular import). Skipping: {e}")
            # Return empty data to break the recursion
            return {
                'problems': pd.DataFrame(),
                'solutions': pd.DataFrame(),
                'maintenance': pd.DataFrame()
            }
        except Exception as e:
            logger.error(f"Error collecting from live system: {e}")
            import traceback
            # Only log full traceback if it's not a recursion error
            if "recursion" not in str(e).lower():
                logger.debug(traceback.format_exc())
        
        return {
            'problems': pd.DataFrame(problems_data) if problems_data else pd.DataFrame(),
            'solutions': pd.DataFrame(solutions_data) if solutions_data else pd.DataFrame(),
            'maintenance': pd.DataFrame()
        }
    
    def _convert_complaint_to_problem(self, complaint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Convert complaint from real-time monitor to problem format.
        
        Args:
            complaint: Complaint dictionary from monitor
            
        Returns:
            Problem dictionary or None
        """
        try:
            description = complaint.get('description', complaint.get('text', ''))
            if not description:
                return None
            
            timestamp = complaint.get('timestamp', datetime.now(timezone.utc))
            if isinstance(timestamp, str):
                from dateutil.parser import parse
                try:
                    timestamp = parse(timestamp)
                except:
                    timestamp = datetime.now(timezone.utc)
            
            location = complaint.get('location', 'Mumbai')
            sentiment_score = complaint.get('sentiment_score', 0.0)
            
            # Determine severity
            if sentiment_score < -0.6:
                severity = 'high'
            elif sentiment_score < -0.3:
                severity = 'medium'
            else:
                severity = 'low'
            
            return {
                'timestamp': timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
                'location': location,
                'location_lat': 19.0760,  # Default Mumbai
                'location_lng': 72.8777,
                'problem_type': complaint.get('category', 'Other'),
                'description': description[:500],
                'severity': severity,
                'sentiment_score': float(sentiment_score),
                'source': 'live_system',
                'source_id': complaint.get('id', '')
            }
        except Exception as e:
            logger.debug(f"Error converting complaint to problem: {e}")
            return None
    
    async def collect_all_sources(self, days_back: int = 365, use_synthetic_if_needed: bool = True, min_samples: int = 100) -> Dict[str, pd.DataFrame]:
        """
        Collect historical data from all available sources.
        
        Args:
            days_back: Number of days to look back
            use_synthetic_if_needed: If True, generate synthetic data if real data is insufficient
            min_samples: Minimum number of samples needed before considering synthetic data
            
        Returns:
            Combined data from all sources (real + synthetic if needed)
        """
        logger.info("Collecting historical data from all sources...")
        
        # Collect from multiple REAL sources (PRIORITY)
        db_data = await self.collect_from_database(days_back)
        file_data = await self.collect_from_files()
        live_data = await self.collect_from_live_system()
        
        # Combine real data from all sources
        combined = {
            'problems': pd.concat([
                db_data['problems'],
                file_data['problems'],
                live_data['problems']
            ], ignore_index=True).drop_duplicates() if not db_data['problems'].empty or not file_data['problems'].empty or not live_data['problems'].empty else pd.DataFrame(),
            
            'solutions': pd.concat([
                db_data['solutions'],
                file_data['solutions'],
                live_data['solutions']
            ], ignore_index=True).drop_duplicates() if not db_data['solutions'].empty or not file_data['solutions'].empty or not live_data['solutions'].empty else pd.DataFrame(),
            
            'maintenance': pd.concat([
                db_data['maintenance'],
                file_data['maintenance'],
                live_data['maintenance']
            ], ignore_index=True).drop_duplicates() if not db_data['maintenance'].empty or not file_data['maintenance'].empty or not live_data['maintenance'].empty else pd.DataFrame()
        }
        
        real_data_count = len(combined['problems'])
        logger.info(f"Real data collected: {real_data_count} problems, "
                   f"{len(combined['solutions'])} solutions, "
                   f"{len(combined['maintenance'])} maintenance records")
        
        # Hybrid approach: Supplement with synthetic data if needed
        if use_synthetic_if_needed and real_data_count < min_samples:
            logger.info(f"Real data ({real_data_count}) below minimum ({min_samples}). Generating synthetic data to supplement...")
            synthetic_data = await self._generate_synthetic_data(
                target_count=min_samples - real_data_count,
                based_on_real=combined['problems'] if not combined['problems'].empty else None
            )
            
            # Combine real + synthetic
            if not synthetic_data['problems'].empty:
                combined['problems'] = pd.concat([combined['problems'], synthetic_data['problems']], ignore_index=True)
                logger.info(f"Added {len(synthetic_data['problems'])} synthetic problems. Total: {len(combined['problems'])}")
        
        logger.info(f"Final combined data: {len(combined['problems'])} problems, "
                   f"{len(combined['solutions'])} solutions, "
                   f"{len(combined['maintenance'])} maintenance records")
        
        return combined
    
    async def _generate_synthetic_data(self, target_count: int, based_on_real: Optional[pd.DataFrame] = None) -> Dict[str, pd.DataFrame]:
        """
        Generate synthetic data based on real data patterns.
        
        Args:
            target_count: Number of synthetic samples to generate
            based_on_real: Real data to base synthetic generation on
            
        Returns:
            Dictionary of dataframes with synthetic data
        """
        logger.info(f"Generating {target_count} synthetic data samples...")
        
        synthetic_problems = []
        import random
        
        # If we have real data, use its patterns
        if based_on_real is not None and not based_on_real.empty:
            # Extract patterns from real data
            problem_types = based_on_real['problem_type'].value_counts().to_dict() if 'problem_type' in based_on_real.columns else {}
            severity_dist = based_on_real['severity'].value_counts().to_dict() if 'severity' in based_on_real.columns else {}
            locations = based_on_real['location'].unique().tolist() if 'location' in based_on_real.columns else ['Mumbai']
            
            # Generate synthetic data matching real patterns
            for i in range(target_count):
                # Sample from real distributions
                problem_type = random.choice(list(problem_types.keys())) if problem_types else 'Road Infrastructure'
                severity = random.choice(list(severity_dist.keys())) if severity_dist else 'medium'
                location = random.choice(locations) if locations else 'Mumbai'
                
                # Generate timestamp (within last year)
                days_ago = random.randint(0, 365)
                timestamp = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
                
                synthetic_problems.append({
                    'timestamp': timestamp,
                    'location': location,
                    'location_lat': 19.0760 + random.uniform(-0.1, 0.1),
                    'location_lng': 72.8777 + random.uniform(-0.1, 0.1),
                    'problem_type': problem_type,
                    'description': f"Synthetic {problem_type.lower()} issue",
                    'severity': severity,
                    'source': 'synthetic',
                    'source_id': f"SYN_{int(time.time())}_{i}",
                    'is_synthetic': True
                })
        else:
            # Generate from scratch with realistic Mumbai patterns
            problem_types = ['Road Infrastructure', 'Water Supply', 'Power Grid', 'Traffic Management', 'Waste Management']
            severity_levels = ['low', 'medium', 'high']
            mumbai_locations = ['Bandra', 'Andheri', 'Juhu', 'Worli', 'Colaba', 'Nariman Point']
            
            for i in range(target_count):
                days_ago = random.randint(0, 365)
                timestamp = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
                
                synthetic_problems.append({
                    'timestamp': timestamp,
                    'location': random.choice(mumbai_locations),
                    'location_lat': 19.0760 + random.uniform(-0.1, 0.1),
                    'location_lng': 72.8777 + random.uniform(-0.1, 0.1),
                    'problem_type': random.choice(problem_types),
                    'description': f"Synthetic infrastructure issue",
                    'severity': random.choice(severity_levels),
                    'source': 'synthetic',
                    'source_id': f"SYN_{int(time.time())}_{i}",
                    'is_synthetic': True
                })
        
        return {
            'problems': pd.DataFrame(synthetic_problems) if synthetic_problems else pd.DataFrame(),
            'solutions': pd.DataFrame(),
            'maintenance': pd.DataFrame()
        }
    
    async def process_and_save(self, data: Dict[str, pd.DataFrame], filename: str = None):
        """
        Process data (feature engineering) and save for training.
        
        Args:
            data: Dictionary of dataframes
            filename: Optional custom filename
        """
        logger.info("Processing and saving historical data...")
        
        # Engineer features
        processed_data = {}
        for data_type, df in data.items():
            if not df.empty:
                processed_df = self.data_collector.engineer_features(df, data_type)
                processed_data[data_type] = processed_df
            else:
                processed_data[data_type] = df
        
        # Save processed data
        await self.data_collector.save_training_data(processed_data, filename)
        
        logger.info("Data processing and saving complete")
    
    async def run_full_pipeline(self, days_back: int = 365):
        """
        Run the complete data collection pipeline.
        
        Args:
            days_back: Number of days to look back
        """
        logger.info("=" * 60)
        logger.info("Starting Historical Data Collection Pipeline")
        logger.info("=" * 60)
        
        # Step 1: Collect from all sources
        data = await self.collect_all_sources(days_back)
        
        # Step 2: Process and save
        await self.process_and_save(data)
        
        logger.info("=" * 60)
        logger.info("Pipeline Complete!")
        logger.info("=" * 60)
        
        return data

