# How to Collect More Data for ML Training

This guide explains multiple ways to collect data for training your ML models.

## Quick Start

The easiest way to collect data is to run the historical data pipeline:

```bash
# Activate virtual environment first
.\venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac

# Run the data collection pipeline
python ml/run_data_pipeline.py
```

This will collect data from all available sources and save it for training.

---

## Method 1: Run Historical Data Pipeline (Recommended)

This collects data from files and the live system:

```bash
cd ml
python run_data_pipeline.py
```

**What it does:**
- Collects from saved data files in `data/` directory
- Collects from live system (real-time problems)
- Saves collected data to `data/historical/`
- Ready for training

**Output:**
- Data saved to `data/historical/training_data_YYYYMMDD_HHMMSS.json`

---

## Method 2: Run Individual Data Collectors

You can run specific collectors to gather data from particular sources:

### Social Media Data
```bash
python test_all_collectors.py
```

This tests and collects from:
- Social media (Twitter, Instagram, etc.)
- Visual data (CCTV, drones, images)
- Sensor data (traffic, air quality)
- Satellite data
- Government data

### Visual Data Only
```bash
python test_visual_collector.py
```

---

## Method 3: Run Live System (Best for Real-Time Data)

The live system continuously collects real-time data:

```bash
# Start the live system
python live_system.py
```

**What it collects:**
- Real-time complaints from social media
- Live weather data
- Traffic conditions
- Sensor readings
- Problems detected by AI
- Solutions generated

**Data is stored in:**
- `live_system.latest_problems` - Latest detected problems
- `live_system.latest_solutions` - Latest generated solutions
- Data files in `data/` directories

**To collect this data for training:**
```bash
# After running live system, run training which will collect from it
python ml/train_all_models.py
```

---

## Method 4: Run Training Pipeline (Collects + Trains)

The training script automatically collects data if needed:

```bash
cd ml
python train_all_models.py
```

**What it does:**
1. Tries to load saved training data
2. If solutions/maintenance missing, collects them automatically
3. Collects from live system if available
4. Trains models with collected data

---

## Method 5: Manual Data Collection Scripts

### Collect Social Media Data
```python
from data_collection.social_media_collector import SocialMediaCollector

collector = SocialMediaCollector({})
data = await collector.get_latest_data()
```

### Collect Visual Data
```python
from data_collection.visual_data_collector import VisualDataCollector

collector = VisualDataCollector({})
await collector.start_collection()
data = await collector.get_latest_data()
```

### Collect Sensor Data
```python
from data_collection.sensor_data_collector import SensorDataCollector

collector = SensorDataCollector({})
await collector.start_collection()
data = await collector.get_latest_data()
```

---

## Where Data is Stored

### Collected Data Locations:
- **Social Media**: `data/social_media/processed_data/`
- **Visual**: `data/visual/processed_images/`
- **Sensors**: `data/sensors/`
- **Historical Training Data**: `data/historical/training_data_*.json`

### Training Data Format:
```json
{
  "problems": [...],      // Problem data points
  "solutions": [...],     // Solution data points
  "maintenance": [...]    // Maintenance records
}
```

---

## Tips for Collecting More Data

### 1. Run Live System Continuously
```bash
# Run in background or as a service
python live_system.py
```
This collects real-time data continuously.

### 2. Schedule Regular Collection
```bash
# Run data pipeline daily (add to cron/scheduler)
python ml/run_data_pipeline.py
```

### 3. Collect from Multiple Sources
- **Social Media**: Run `test_all_collectors.py` to collect social media posts
- **Visual**: Run `test_visual_collector.py` to collect images
- **Sensors**: Ensure sensor data collectors are running
- **Live System**: Keep `live_system.py` running

### 4. Check Data Quality
After collection, check:
```bash
# View collected data
python -c "import json; data = json.load(open('data/historical/training_data_*.json')); print(f'Problems: {len(data[\"problems\"])}, Solutions: {len(data[\"solutions\"])}, Maintenance: {len(data[\"maintenance\"])}')"
```

---

## Troubleshooting

### No Data Collected?

1. **Check if collectors are configured:**
   - Verify API keys in `free_api_config.py`
   - Check `config/settings.py` for collector settings

2. **Check data directories:**
   ```bash
   ls data/social_media/processed_data/
   ls data/visual/processed_images/
   ```

3. **Run with verbose logging:**
   ```bash
   python ml/run_data_pipeline.py --verbose
   ```

### Solutions/Maintenance Still 0?

- Solutions are collected from `live_system.latest_solutions`
- Ensure live system is running and generating solutions
- Maintenance records need to be tracked when maintenance is performed

---

## Recommended Workflow

1. **Start Live System** (collects real-time data):
   ```bash
   python live_system.py
   ```

2. **Run Data Pipeline** (collects historical data):
   ```bash
   python ml/run_data_pipeline.py
   ```

3. **Train Models** (uses collected data):
   ```bash
   python ml/train_all_models.py
   ```

4. **Repeat** - Run steps 1-3 regularly to keep models updated with fresh data

---

## Next Steps

After collecting data:
1. Check data quality and quantity
2. Run training: `python ml/train_all_models.py`
3. Test models: `python ml/test_ml_models.py`
4. Integrate with live system: `python ml/integration_live_system.py`

---

## Summary

**Easiest Method:**
```bash
python ml/run_data_pipeline.py  # Collects all data
python ml/train_all_models.py  # Trains with collected data
```

**Best for Real-Time:**
```bash
python live_system.py  # Runs continuously, collects real-time data
```

**For Specific Sources:**
```bash
python test_all_collectors.py  # Tests and collects from all collectors
```

