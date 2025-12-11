"""
Integration Script for ML Modules with Live System
==================================================

Integrates trained ML models with the live infrastructure system:
- Problem prediction using trained models
- Severity prediction enhancement
- Multi-language NLP for complaints
- Predictive analytics for maintenance
"""

import logging
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import asyncio
import joblib
import json

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.multilang_nlp import MultiLanguageNLP
from ml.predictive_analytics import PredictiveAnalytics
from ml.cv_models import DamageDetectionCV

logger = logging.getLogger(__name__)

class LiveSystemMLIntegration:
    """
    Integrates ML models with the live infrastructure system.
    
    Features:
    - Enhanced problem detection with ML predictions
    - Multi-language complaint processing
    - Predictive maintenance scheduling
    - CV-based damage assessment
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize ML integration with live system.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.models_dir = Path(config.get("models_dir", "models/trained"))
        
        # Initialize ML components
        self.multilang_nlp = MultiLanguageNLP(config)
        self.predictive_analytics = PredictiveAnalytics(config)
        self.cv_detector = DamageDetectionCV(config)
        
        # Load trained ML models
        self.ml_models = {}
        self._load_trained_models()
        
        logger.info("LiveSystemMLIntegration initialized")
    
    def _load_trained_models(self):
        """Load trained ML models from disk."""
        try:
            # Problem prediction model
            problem_model_path = self.models_dir / "problem_prediction_model.pkl"
            if problem_model_path.exists():
                self.ml_models['problem_prediction'] = joblib.load(problem_model_path)
                logger.info("Loaded problem prediction model")
            
            # Severity prediction model
            severity_model_path = self.models_dir / "severity_prediction_model.pkl"
            if severity_model_path.exists():
                self.severity_model = joblib.load(severity_model_path)
                logger.info("Loaded severity prediction model")
            
            # Solution effectiveness model
            solution_model_path = self.models_dir / "solution_effectiveness_model.pkl"
            if solution_model_path.exists():
                self.ml_models['solution_effectiveness'] = joblib.load(solution_model_path)
                logger.info("Loaded solution effectiveness model")
            
            # Maintenance scheduling model
            maintenance_model_path = self.models_dir / "maintenance_scheduling_model.pkl"
            if maintenance_model_path.exists():
                self.ml_models['maintenance_scheduling'] = joblib.load(maintenance_model_path)
                logger.info("Loaded maintenance scheduling model")
            
        except Exception as e:
            logger.warning(f"Could not load some ML models: {e}")
    
    async def enhance_problem_detection(self, complaint: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance problem detection with ML predictions and multi-language NLP.
        
        Args:
            complaint: Complaint dictionary with text and metadata
            
        Returns:
            Enhanced problem detection with ML predictions
        """
        try:
            complaint_text = complaint.get('text', complaint.get('description', ''))
            if not complaint_text:
                return complaint
            
            # Detect language and analyze sentiment
            language = self.multilang_nlp.detect_language(complaint_text)
            sentiment = self.multilang_nlp.analyze_sentiment(complaint_text, language)
            
            # Extract location in multiple languages
            locations = self.multilang_nlp.extract_location(complaint_text, language)
            
            # Classify problem type
            problem_classification = self.multilang_nlp.classify_problem(complaint_text, language)
            
            # Predict problem likelihood if model available
            problem_prediction = None
            if self.ml_models.get('problem_prediction'):
                problem_prediction = await self._predict_problem_likelihood(complaint)
            
            # Enhance complaint with ML insights
            enhanced_complaint = {
                **complaint,
                'ml_enhancements': {
                    'detected_language': language,
                    'sentiment_analysis': sentiment,
                    'extracted_locations': locations,
                    'problem_classification': problem_classification,
                    'problem_prediction': problem_prediction
                }
            }
            
            return enhanced_complaint
            
        except Exception as e:
            logger.error(f"Error enhancing problem detection: {e}")
            return complaint
    
    async def _predict_problem_likelihood(self, complaint: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict likelihood of problem using trained model.
        
        Args:
            complaint: Complaint data
            
        Returns:
            Prediction results
        """
        try:
            model = self.ml_models.get('problem_prediction')
            if not model:
                return None
            
            # Extract features (this would match training features)
            features = {
                'location_lat': complaint.get('location', {}).get('lat', 19.0760),
                'location_lng': complaint.get('location', {}).get('lng', 72.8777),
                'weather_temp': complaint.get('weather', {}).get('temperature', 28),
                'weather_rainfall': complaint.get('weather', {}).get('rainfall', 0),
                'traffic_level': complaint.get('traffic', {}).get('level', 0.5),
                'hour': complaint.get('timestamp', {}).get('hour', 12),
                'day_of_week': complaint.get('timestamp', {}).get('day_of_week', 0),
                'month': complaint.get('timestamp', {}).get('month', 1)
            }
            
            # Convert to array for model prediction
            # Note: This is simplified - actual implementation would need proper feature engineering
            import numpy as np
            feature_array = np.array([[features.get('location_lat', 19.0760),
                                      features.get('location_lng', 72.8777),
                                      features.get('weather_temp', 28),
                                      features.get('weather_rainfall', 0),
                                      features.get('traffic_level', 0.5),
                                      features.get('hour', 12),
                                      features.get('day_of_week', 0),
                                      features.get('month', 1)]])
            
            # Predict
            prediction = model.predict_proba(feature_array)[0] if hasattr(model, 'predict_proba') else [0.5, 0.5]
            
            return {
                'problem_likelihood': float(prediction[1]) if len(prediction) > 1 else 0.5,
                'confidence': float(max(prediction))
            }
            
        except Exception as e:
            logger.error(f"Error in problem prediction: {e}")
            return None
    
    async def predict_severity_ml(self, problem: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict problem severity using trained ML model.
        
        Args:
            problem: Problem data
            
        Returns:
            Severity prediction
        """
        try:
            if 'severity_prediction' not in self.ml_models:
                return {'severity': problem.get('severity', 'medium'), 'method': 'default'}
            
            model = self.ml_models['severity_prediction']
            
            # Extract features (simplified - would need proper feature engineering)
            import numpy as np
            features = np.array([[
                problem.get('problem_type_encoded', 0),
                problem.get('location_lat', 19.0760),
                problem.get('location_lng', 72.8777),
                problem.get('weather_temp', 28),
                problem.get('weather_rainfall', 0),
                problem.get('traffic_level', 0.5),
                problem.get('hour', 12),
                problem.get('day_of_week', 0),
                problem.get('month', 1)
            ]])
            
            # Predict severity
            severity_encoded = model.predict(features)[0]
            
            # Decode severity (would need label encoder)
            severity_map = {0: 'low', 1: 'medium', 2: 'high', 3: 'critical'}
            predicted_severity = severity_map.get(severity_encoded, 'medium')
            
            return {
                'severity': predicted_severity,
                'method': 'ml_model',
                'confidence': 0.75
            }
            
        except Exception as e:
            logger.error(f"Error in severity prediction: {e}")
            return {'severity': problem.get('severity', 'medium'), 'method': 'fallback'}
    
    async def analyze_image_damage(self, image_path: str) -> Dict[str, Any]:
        """
        Analyze infrastructure damage from image using CV models.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Damage analysis results
        """
        try:
            # Detect damage
            detections = self.cv_detector.detect_damage_yolo(image_path)
            
            # Assess severity
            severity = self.cv_detector.assess_severity_from_image(image_path, detections)
            
            return {
                'detections': detections,
                'severity_assessment': severity,
                'image_path': image_path
            }
            
        except Exception as e:
            logger.error(f"Error analyzing image damage: {e}")
            return {
                'detections': [],
                'severity_assessment': {'overall_severity': 'none'},
                'error': str(e)
            }
    
    async def get_maintenance_predictions(self, components: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get predictive maintenance recommendations.
        
        Args:
            components: List of infrastructure components
            
        Returns:
            Maintenance predictions and schedule
        """
        try:
            # Optimize maintenance schedule
            schedule = self.predictive_analytics.optimize_maintenance_schedule(components)
            
            # Assess risks for each component
            risk_assessments = []
            for component in components:
                risk = self.predictive_analytics.assess_risk(component)
                risk_assessments.append({
                    'component_id': component.get('id', 'unknown'),
                    'risk_assessment': risk
                })
            
            return {
                'maintenance_schedule': schedule,
                'risk_assessments': risk_assessments
            }
            
        except Exception as e:
            logger.error(f"Error getting maintenance predictions: {e}")
            return {'error': str(e)}
    
    async def predict_failures(self, historical_data: Any, forecast_days: int = 30) -> Dict[str, Any]:
        """
        Predict infrastructure failures.
        
        Args:
            historical_data: Historical failure data
            forecast_days: Days to forecast ahead
            
        Returns:
            Failure predictions
        """
        try:
            import pandas as pd
            
            # Convert to DataFrame if needed
            if not isinstance(historical_data, pd.DataFrame):
                historical_data = pd.DataFrame(historical_data) if historical_data else pd.DataFrame()
            
            predictions = self.predictive_analytics.predict_failures(historical_data, forecast_days)
            return predictions
            
        except Exception as e:
            logger.error(f"Error predicting failures: {e}")
            return {'error': str(e)}

