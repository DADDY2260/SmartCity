"""
Training Script for All ML Models
=================================

Main script to train all ML models:
1. Problem prediction
2. Severity prediction
3. Solution effectiveness
4. Maintenance scheduling
"""

import asyncio
import logging
import sys
from pathlib import Path
import json
from datetime import datetime, timezone
import pandas as pd

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.training_data_collector import HistoricalDataCollector
from ml.model_trainer import MLModelTrainer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    """Main training function."""
    logger.info("=" * 60)
    logger.info("Starting ML Model Training Pipeline")
    logger.info("=" * 60)
    
    config = {
        "data_dir": "data/historical",
        "models_dir": "models/trained"
    }
    
    # Initialize collectors and trainers
    data_collector = HistoricalDataCollector(config)
    model_trainer = MLModelTrainer(config)
    
    # Step 1: Try to load saved training data, otherwise collect new data
    logger.info("\n[Step 1] Loading training data...")
    training_data = data_collector.load_latest_training_data()
    
    if training_data is None or training_data.get('problems', pd.DataFrame()).empty:
        logger.info("No saved training data found. Collecting new data...")
        training_data = await data_collector.collect_all_training_data()
    else:
        logger.info("✅ Loaded saved training data from previous pipeline run")
        
        # Check if solutions or maintenance data is missing and collect if needed
        solutions_df = training_data.get('solutions', pd.DataFrame())
        maintenance_df = training_data.get('maintenance', pd.DataFrame())
        
        if solutions_df.empty or maintenance_df.empty:
            logger.info("Solutions or maintenance data missing. Collecting additional data...")
            if solutions_df.empty:
                logger.info("Collecting solution data...")
                solutions_df = await data_collector.collect_solution_data()
                training_data['solutions'] = solutions_df
            if maintenance_df.empty:
                logger.info("Collecting maintenance data...")
                maintenance_df = await data_collector.collect_maintenance_data()
                training_data['maintenance'] = maintenance_df
            
            logger.info(f"Updated training data: {len(training_data.get('problems', pd.DataFrame()))} problems, "
                       f"{len(solutions_df)} solutions, {len(maintenance_df)} maintenance records")
    
    # Step 2: Engineer features
    logger.info("\n[Step 2] Engineering features...")
    problems_df = data_collector.engineer_features(training_data['problems'], 'problems')
    solutions_df = data_collector.engineer_features(training_data['solutions'], 'solutions')
    maintenance_df = data_collector.engineer_features(training_data['maintenance'], 'maintenance')
    
    # Step 3: Train models
    logger.info("\n[Step 3] Training ML models...")
    results = []
    
    # Train problem prediction model
    if not problems_df.empty:
        logger.info("\n  Training problem prediction model...")
        result = model_trainer.train_problem_prediction_model(problems_df)
        results.append(result)
    
    # Train severity prediction model
    if not problems_df.empty:
        logger.info("\n  Training severity prediction model...")
        result = model_trainer.train_severity_prediction_model(problems_df)
        results.append(result)
    
    # Train solution effectiveness model
    if not solutions_df.empty:
        logger.info("\n  Training solution effectiveness model...")
        result = model_trainer.train_solution_effectiveness_model(solutions_df)
        results.append(result)
    
    # Train maintenance scheduling model
    if not maintenance_df.empty:
        logger.info("\n  Training maintenance scheduling model...")
        result = model_trainer.train_maintenance_scheduling_model(maintenance_df)
        results.append(result)
    
    # Step 4: Save metadata
    logger.info("\n[Step 4] Saving training metadata...")
    model_trainer.save_training_metadata(results)
    
    # Step 5: Summary
    logger.info("\n" + "=" * 60)
    logger.info("Training Complete!")
    logger.info("=" * 60)
    logger.info(f"Models trained: {len(results)}")
    for result in results:
        logger.info(f"  - {result['model_type']}: {result.get('accuracy', result.get('r2_score', 'N/A'))}")
    logger.info("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())

