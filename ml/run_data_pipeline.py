"""
Run Historical Data Collection Pipeline
=======================================

Main script to run the historical data collection pipeline.
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.historical_data_pipeline import HistoricalDataPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    """Run the data collection pipeline."""
    config = {
        "data_dir": "data/historical",
        "models_dir": "models/trained",
        "collection_interval_hours": 24
    }
    
    pipeline = HistoricalDataPipeline(config)
    
    # Run full pipeline
    data = await pipeline.run_full_pipeline(days_back=365)
    
    logger.info("\n✅ Data collection pipeline complete!")
    logger.info(f"Collected data ready for training in: {config['data_dir']}")

if __name__ == "__main__":
    asyncio.run(main())

