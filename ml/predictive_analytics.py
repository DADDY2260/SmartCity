"""
Predictive Analytics for Infrastructure Failures
=================================================

Forecasts infrastructure failures and maintenance needs using:
- Time-series forecasting
- Risk assessment models
- Maintenance scheduling optimization
- Cost prediction
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional, Tuple
import logging
import json

# Time-series forecasting libraries
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    logger.warning("Prophet not available, using simpler forecasting")

try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

logger = logging.getLogger(__name__)

class PredictiveAnalytics:
    """
    Predictive analytics for infrastructure failure forecasting.
    
    Features:
    - Failure prediction using time-series analysis
    - Maintenance scheduling optimization
    - Risk assessment and scoring
    - Cost prediction for maintenance/repairs
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize predictive analytics engine.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.models_dir = Path(config.get("models_dir", "models/trained"))
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        self.models = {}
        self.scalers = {}
        
        logger.info("PredictiveAnalytics initialized")
    
    def predict_failures(self, historical_data: pd.DataFrame, forecast_days: int = 30) -> Dict[str, Any]:
        """
        Predict infrastructure failures for the next N days.
        
        Args:
            historical_data: Historical failure data with timestamps
            forecast_days: Number of days to forecast ahead
            
        Returns:
            Prediction results with failure probabilities
        """
        logger.info(f"Predicting failures for next {forecast_days} days...")
        
        if historical_data.empty or 'timestamp' not in historical_data.columns:
            logger.warning("Insufficient historical data, returning default predictions")
            return self._default_failure_predictions(forecast_days)
        
        try:
            # Prepare time-series data
            historical_data['timestamp'] = pd.to_datetime(historical_data['timestamp'])
            historical_data = historical_data.sort_values('timestamp')
            
            # Aggregate failures by day
            daily_failures = historical_data.groupby(
                historical_data['timestamp'].dt.date
            ).size().reset_index(name='failure_count')
            
            daily_failures['ds'] = pd.to_datetime(daily_failures['timestamp'])
            daily_failures['y'] = daily_failures['failure_count']
            
            if len(daily_failures) < 7:
                logger.warning("Insufficient data points for time-series, using simple average")
                avg_failures = daily_failures['y'].mean() if len(daily_failures) > 0 else 2.0
                predictions = {
                    'predicted_failures_per_day': float(avg_failures),
                    'total_predicted_failures': float(avg_failures * forecast_days),
                    'confidence': 0.5,
                    'method': 'simple_average'
                }
            elif PROPHET_AVAILABLE:
                # Use Prophet for time-series forecasting
                model = Prophet(
                    yearly_seasonality=True,
                    weekly_seasonality=True,
                    daily_seasonality=False
                )
                model.fit(daily_failures[['ds', 'y']])
                
                # Create future dataframe
                future = model.make_future_dataframe(periods=forecast_days)
                forecast = model.predict(future)
                
                # Get predictions for future dates
                future_forecast = forecast.tail(forecast_days)
                predicted_failures = future_forecast['yhat'].values
                
                predictions = {
                    'predicted_failures_per_day': float(np.mean(predicted_failures)),
                    'total_predicted_failures': float(np.sum(predicted_failures)),
                    'daily_predictions': predicted_failures.tolist(),
                    'confidence_intervals': {
                        'lower': future_forecast['yhat_lower'].values.tolist(),
                        'upper': future_forecast['yhat_upper'].values.tolist()
                    },
                    'confidence': 0.75,
                    'method': 'prophet'
                }
            else:
                # Simple moving average with trend
                window = min(7, len(daily_failures))
                avg_failures = daily_failures['y'].rolling(window=window).mean().iloc[-1]
                trend = (daily_failures['y'].iloc[-1] - daily_failures['y'].iloc[0]) / len(daily_failures)
                
                predicted_daily = avg_failures + (trend * forecast_days / 2)
                predictions = {
                    'predicted_failures_per_day': float(predicted_daily),
                    'total_predicted_failures': float(predicted_daily * forecast_days),
                    'confidence': 0.6,
                    'method': 'moving_average'
                }
            
            predictions['forecast_days'] = forecast_days
            predictions['prediction_date'] = datetime.now(timezone.utc).isoformat()
            
            logger.info(f"Predicted {predictions['total_predicted_failures']:.1f} failures in next {forecast_days} days")
            return predictions
            
        except Exception as e:
            logger.error(f"Error in failure prediction: {e}")
            return self._default_failure_predictions(forecast_days)
    
    def _default_failure_predictions(self, forecast_days: int) -> Dict[str, Any]:
        """Return default predictions when data is insufficient."""
        return {
            'predicted_failures_per_day': 2.0,
            'total_predicted_failures': float(2.0 * forecast_days),
            'confidence': 0.3,
            'method': 'default',
            'forecast_days': forecast_days,
            'prediction_date': datetime.now(timezone.utc).isoformat()
        }
    
    def assess_risk(self, infrastructure_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess risk of failure for infrastructure components.
        
        Args:
            infrastructure_data: Dictionary with component information
            
        Returns:
            Risk assessment with scores and recommendations
        """
        logger.info("Assessing infrastructure risk...")
        
        # Risk factors
        risk_factors = {
            'age': infrastructure_data.get('age_years', 0),
            'last_maintenance_days': infrastructure_data.get('days_since_maintenance', 365),
            'problem_frequency': infrastructure_data.get('problems_last_year', 0),
            'weather_exposure': infrastructure_data.get('weather_exposure_score', 0.5),
            'traffic_load': infrastructure_data.get('traffic_load_score', 0.5)
        }
        
        # Calculate risk score (0-1)
        age_risk = min(1.0, risk_factors['age'] / 50)  # Max risk at 50 years
        maintenance_risk = min(1.0, risk_factors['last_maintenance_days'] / 730)  # Max risk at 2 years
        problem_risk = min(1.0, risk_factors['problem_frequency'] / 10)  # Max risk at 10 problems/year
        
        # Weighted risk score
        risk_score = (
            age_risk * 0.3 +
            maintenance_risk * 0.3 +
            problem_risk * 0.2 +
            risk_factors['weather_exposure'] * 0.1 +
            risk_factors['traffic_load'] * 0.1
        )
        
        # Risk level
        if risk_score < 0.3:
            risk_level = 'low'
        elif risk_score < 0.6:
            risk_level = 'medium'
        elif risk_score < 0.8:
            risk_level = 'high'
        else:
            risk_level = 'critical'
        
        # Recommendations
        recommendations = []
        if maintenance_risk > 0.7:
            recommendations.append("Schedule immediate maintenance")
        if problem_risk > 0.6:
            recommendations.append("Increase monitoring frequency")
        if age_risk > 0.8:
            recommendations.append("Consider infrastructure replacement")
        
        return {
            'risk_score': float(risk_score),
            'risk_level': risk_level,
            'risk_factors': risk_factors,
            'recommendations': recommendations,
            'assessment_date': datetime.now(timezone.utc).isoformat()
        }
    
    def optimize_maintenance_schedule(self, components: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Optimize maintenance scheduling for multiple components.
        
        Args:
            components: List of infrastructure components with their data
            
        Returns:
            Optimized maintenance schedule
        """
        logger.info(f"Optimizing maintenance schedule for {len(components)} components...")
        
        scheduled_maintenance = []
        total_cost = 0.0
        
        for component in components:
            risk_assessment = self.assess_risk(component)
            
            # Determine maintenance priority
            if risk_assessment['risk_level'] in ['critical', 'high']:
                priority = 'urgent'
                days_until = 7
            elif risk_assessment['risk_level'] == 'medium':
                priority = 'normal'
                days_until = 30
            else:
                priority = 'low'
                days_until = 90
            
            # Estimate cost
            base_cost = component.get('base_maintenance_cost', 10000)
            cost_multiplier = {
                'urgent': 1.5,
                'normal': 1.0,
                'low': 0.8
            }[priority]
            
            estimated_cost = base_cost * cost_multiplier
            
            scheduled_maintenance.append({
                'component_id': component.get('id', 'unknown'),
                'component_type': component.get('type', 'unknown'),
                'priority': priority,
                'scheduled_date': (datetime.now(timezone.utc) + timedelta(days=days_until)).isoformat(),
                'days_until': days_until,
                'estimated_cost': float(estimated_cost),
                'risk_score': risk_assessment['risk_score'],
                'risk_level': risk_assessment['risk_level']
            })
            
            total_cost += estimated_cost
        
        # Sort by priority and risk
        scheduled_maintenance.sort(key=lambda x: (
            {'urgent': 0, 'normal': 1, 'low': 2}[x['priority']],
            -x['risk_score']
        ))
        
        return {
            'scheduled_maintenance': scheduled_maintenance,
            'total_estimated_cost': float(total_cost),
            'components_count': len(components),
            'schedule_date': datetime.now(timezone.utc).isoformat()
        }
    
    def predict_maintenance_cost(self, component_data: Dict[str, Any], maintenance_type: str = 'standard') -> Dict[str, Any]:
        """
        Predict maintenance/repair costs.
        
        Args:
            component_data: Component information
            maintenance_type: Type of maintenance ('standard', 'repair', 'replacement')
            
        Returns:
            Cost prediction with breakdown
        """
        logger.info(f"Predicting {maintenance_type} cost...")
        
        base_cost = component_data.get('base_cost', 10000)
        age = component_data.get('age_years', 0)
        severity = component_data.get('current_severity', 'medium')
        
        # Cost multipliers
        age_multiplier = 1.0 + (age / 50) * 0.3  # 30% increase over 50 years
        
        severity_multipliers = {
            'low': 0.8,
            'medium': 1.0,
            'high': 1.5,
            'critical': 2.0
        }
        severity_multiplier = severity_multipliers.get(severity, 1.0)
        
        type_multipliers = {
            'standard': 1.0,
            'repair': 1.5,
            'replacement': 3.0
        }
        type_multiplier = type_multipliers.get(maintenance_type, 1.0)
        
        predicted_cost = base_cost * age_multiplier * severity_multiplier * type_multiplier
        
        cost_breakdown = {
            'base_cost': float(base_cost),
            'age_multiplier': float(age_multiplier),
            'severity_multiplier': float(severity_multiplier),
            'type_multiplier': float(type_multiplier),
            'predicted_cost': float(predicted_cost),
            'maintenance_type': maintenance_type
        }
        
        return cost_breakdown

