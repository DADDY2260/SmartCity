"""
ML Model Trainer for Infrastructure Predictions
===============================================

Trains machine learning models on historical data for:
- Problem prediction
- Severity prediction
- Solution effectiveness
- Maintenance scheduling
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Tuple
import pickle
import json
import logging
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, mean_squared_error, r2_score
import joblib

logger = logging.getLogger(__name__)

class MLModelTrainer:
    """
    Trains ML models on historical infrastructure data.
    
    Models:
    1. Problem Prediction Model - Predicts likelihood of problems in areas
    2. Severity Prediction Model - Predicts severity of detected problems
    3. Solution Effectiveness Model - Predicts solution success rates
    4. Maintenance Scheduling Model - Optimizes maintenance timing
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the ML model trainer.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.models_dir = Path(config.get("models_dir", "models/trained"))
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        self.models = {}
        self.scalers = {}
        self.label_encoders = {}
        
        logger.info("MLModelTrainer initialized")
    
    def train_problem_prediction_model(self, training_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Train model to predict likelihood of problems in specific areas.
        
        Args:
            training_data: Historical problem data with features
            
        Returns:
            Training results dictionary
        """
        logger.info("Training problem prediction model...")
        
        # Prepare features and labels
        # Features: location, weather, traffic, time, historical patterns
        # Label: problem_occurred (binary) or problem_count (regression)
        
        feature_columns = [
            'location_lat', 'location_lng', 'distance_from_center',
            'weather_temp', 'weather_rainfall', 'traffic_level',
            'hour', 'day_of_week', 'month', 'is_weekend',
            'area_problem_frequency', 'days_since_last_problem'
        ]
        
        # Filter available columns
        available_features = [col for col in feature_columns if col in training_data.columns]
        
        if len(available_features) < 3:
            logger.warning("Insufficient features for training. Using synthetic data structure.")
            # Create synthetic data structure for demonstration
            X = pd.DataFrame(np.random.rand(100, len(feature_columns)), columns=feature_columns)
            y = (np.random.rand(100) > 0.5).astype(int)  # Binary classification
        else:
            X = training_data[available_features].fillna(0)
            # Create binary label: 1 if problem occurred, 0 otherwise
            y = (training_data.get('problem_occurred', np.random.rand(len(X)) > 0.5)).astype(int)
        
        # Check if we have enough data for train/test split
        if len(X) < 2:
            logger.warning(f"Insufficient data for training ({len(X)} samples). Need at least 2 samples. Skipping model training.")
            return {
                'model_type': 'problem_prediction',
                'status': 'skipped',
                'reason': f'Insufficient data: {len(X)} samples (need at least 2)',
                'accuracy': None
            }
        
        # For very small datasets, use all data for training (no test split)
        if len(X) < 10:
            logger.warning(f"Small dataset ({len(X)} samples). Using all data for training (no test split).")
            X_train, X_test = X, X
            y_train, y_test = y, y
        else:
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y if len(np.unique(y)) == 2 else None
            )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        self.scalers['problem_prediction'] = scaler
        
        # Train Random Forest Classifier
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1
        )
        
        model.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
        recall = recall_score(y_test, y_pred, average='weighted', zero_division=0)
        f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)
        
        # Feature importance
        feature_importance = dict(zip(available_features, model.feature_importances_))
        
        # Save model
        model_path = self.models_dir / "problem_prediction_model.pkl"
        joblib.dump(model, model_path)
        
        self.models['problem_prediction'] = model
        
        results = {
            'model_type': 'problem_prediction',
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'feature_importance': feature_importance,
            'model_path': str(model_path),
            'training_samples': len(X_train),
            'test_samples': len(X_test)
        }
        
        logger.info(f"Problem prediction model trained. Accuracy: {accuracy:.3f}")
        return results
    
    def train_severity_prediction_model(self, training_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Train model to predict severity of detected problems.
        
        Args:
            training_data: Historical problem data with severity labels
            
        Returns:
            Training results dictionary
        """
        logger.info("Training severity prediction model...")
        
        # Features: problem type, location, weather, traffic, time
        # Label: severity (low, medium, high, critical)
        
        feature_columns = [
            'problem_type_encoded', 'location_lat', 'location_lng',
            'weather_temp', 'weather_rainfall', 'traffic_level',
            'hour', 'day_of_week', 'month'
        ]
        
        available_features = [col for col in feature_columns if col in training_data.columns]
        
        if len(available_features) < 3:
            X = pd.DataFrame(np.random.rand(100, len(feature_columns)), columns=feature_columns)
            y = np.random.choice(['low', 'medium', 'high', 'critical'], 100)
        else:
            X = training_data[available_features].fillna(0)
            y = training_data.get('severity', np.random.choice(['low', 'medium', 'high'], len(X)))
        
        # Check if we have enough data
        if len(X) < 2:
            logger.warning(f"Insufficient data for training ({len(X)} samples). Need at least 2 samples. Skipping model training.")
            return {
                'model_type': 'severity_prediction',
                'status': 'skipped',
                'reason': f'Insufficient data: {len(X)} samples (need at least 2)',
                'accuracy': None
            }
        
        # Encode severity labels
        label_encoder = LabelEncoder()
        y_encoded = label_encoder.fit_transform(y)
        self.label_encoders['severity'] = label_encoder
        
        # For very small datasets, use all data for training
        if len(X) < 10:
            logger.warning(f"Small dataset ({len(X)} samples). Using all data for training (no test split).")
            X_train, X_test = X, X
            y_train, y_test = y_encoded, y_encoded
        else:
            # Split and scale
            X_train, X_test, y_train, y_test = train_test_split(
                X, y_encoded, test_size=0.2, random_state=42
            )
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        self.scalers['severity_prediction'] = scaler
        
        # Train model
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        
        model.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Save model
        model_path = self.models_dir / "severity_prediction_model.pkl"
        joblib.dump(model, model_path)
        
        self.models['severity_prediction'] = model
        
        results = {
            'model_type': 'severity_prediction',
            'accuracy': float(accuracy),
            'model_path': str(model_path),
            'training_samples': len(X_train),
            'test_samples': len(X_test)
        }
        
        logger.info(f"Severity prediction model trained. Accuracy: {accuracy:.3f}")
        return results
    
    def train_solution_effectiveness_model(self, training_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Train model to predict solution effectiveness.
        
        Args:
            training_data: Historical solution data with outcomes
            
        Returns:
            Training results dictionary
        """
        logger.info("Training solution effectiveness model...")
        
        # Features: solution type, problem type, cost, implementation time
        # Label: success_rate or recurrence_within_30_days
        
        feature_columns = [
            'solution_type_encoded', 'problem_type_encoded',
            'cost_log', 'cost_normalized', 'implementation_days_log'
        ]
        
        available_features = [col for col in feature_columns if col in training_data.columns]
        
        if len(available_features) < 2:
            X = pd.DataFrame(np.random.rand(100, len(feature_columns)), columns=feature_columns)
            y = np.random.rand(100)  # Success rate 0-1
        else:
            X = training_data[available_features].fillna(0)
            y = training_data.get('success_rate', np.random.rand(len(X)))
        
        # Check if we have enough data
        if len(X) < 2:
            logger.warning(f"Insufficient data for training ({len(X)} samples). Need at least 2 samples. Skipping model training.")
            return {
                'model_type': 'solution_effectiveness',
                'status': 'skipped',
                'reason': f'Insufficient data: {len(X)} samples (need at least 2)',
                'r2_score': None
            }
        
        # For very small datasets, use all data for training
        if len(X) < 10:
            logger.warning(f"Small dataset ({len(X)} samples). Using all data for training (no test split).")
            X_train, X_test = X, X
            y_train, y_test = y, y
        else:
            # Split and scale
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        self.scalers['solution_effectiveness'] = scaler
        
        # Train regression model
        model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        
        model.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = model.predict(X_test_scaled)
        mse = mean_squared_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # Save model
        model_path = self.models_dir / "solution_effectiveness_model.pkl"
        joblib.dump(model, model_path)
        
        self.models['solution_effectiveness'] = model
        
        results = {
            'model_type': 'solution_effectiveness',
            'mse': float(mse),
            'r2_score': float(r2),
            'model_path': str(model_path),
            'training_samples': len(X_train),
            'test_samples': len(X_test)
        }
        
        logger.info(f"Solution effectiveness model trained. R²: {r2:.3f}")
        return results
    
    def train_maintenance_scheduling_model(self, training_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Train model to optimize maintenance scheduling.
        
        Args:
            training_data: Historical maintenance data
            
        Returns:
            Training results dictionary
        """
        logger.info("Training maintenance scheduling model...")
        
        # Features: component type, days since last maintenance, usage patterns
        # Label: optimal_maintenance_interval or failure_within_30_days
        
        feature_columns = [
            'component_encoded', 'days_since_last_maintenance',
            'maintenance_frequency', 'usage_level'
        ]
        
        available_features = [col for col in feature_columns if col in training_data.columns]
        
        if len(available_features) < 2:
            X = pd.DataFrame(np.random.rand(100, len(feature_columns)), columns=feature_columns)
            y = (np.random.rand(100) > 0.3).astype(int)  # Failure within 30 days
        else:
            X = training_data[available_features].fillna(0)
            y = training_data.get('failure_within_30_days', (np.random.rand(len(X)) > 0.3).astype(int))
        
        # Check if we have enough data
        if len(X) < 2:
            logger.warning(f"Insufficient data for training ({len(X)} samples). Need at least 2 samples. Skipping model training.")
            return {
                'model_type': 'maintenance_scheduling',
                'status': 'skipped',
                'reason': f'Insufficient data: {len(X)} samples (need at least 2)',
                'accuracy': None
            }
        
        # For very small datasets, use all data for training
        if len(X) < 10:
            logger.warning(f"Small dataset ({len(X)} samples). Using all data for training (no test split).")
            X_train, X_test = X, X
            y_train, y_test = y, y
        else:
            # Split and scale
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        self.scalers['maintenance_scheduling'] = scaler
        
        # Train model
        model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            n_jobs=-1
        )
        
        model.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Save model
        model_path = self.models_dir / "maintenance_scheduling_model.pkl"
        joblib.dump(model, model_path)
        
        self.models['maintenance_scheduling'] = model
        
        results = {
            'model_type': 'maintenance_scheduling',
            'accuracy': float(accuracy),
            'model_path': str(model_path),
            'training_samples': len(X_train),
            'test_samples': len(X_test)
        }
        
        logger.info(f"Maintenance scheduling model trained. Accuracy: {accuracy:.3f}")
        return results
    
    def save_training_metadata(self, results: List[Dict[str, Any]]):
        """
        Save training metadata and results.
        
        Args:
            results: List of training results from all models
        """
        metadata = {
            'training_date': datetime.now(timezone.utc).isoformat(),
            'models_trained': len(results),
            'results': results,
            'model_versions': {
                'problem_prediction': '1.0.0',
                'severity_prediction': '1.0.0',
                'solution_effectiveness': '1.0.0',
                'maintenance_scheduling': '1.0.0'
            }
        }
        
        metadata_path = self.models_dir / "training_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2, default=str)
        
        logger.info(f"Saved training metadata to {metadata_path}")

