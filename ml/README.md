# 🤖 ML Module - Complete Guide

## Overview

This module contains all machine learning enhancements for the CNM project:
1. **Historical Data Training** - Train ML models on past data
2. **Computer Vision** - Automated damage assessment from images
3. **Multi-Language NLP** - Hindi/Marathi/English complaint processing
4. **Predictive Analytics** - Failure forecasting and maintenance optimization

---

## Quick Start

### 1. Install Dependencies

```bash
pip install ultralytics joblib prophet langdetect googletrans
```

### 2. Collect Historical Data

```bash
python ml/run_data_pipeline.py
```

This will:
- Collect data from database, files, and live system
- Process and engineer features
- Save to `data/historical/` for training

### 3. Train ML Models

```bash
python ml/train_all_models.py
```

This will train:
- Problem prediction model
- Severity prediction model
- Solution effectiveness model
- Maintenance scheduling model

Models will be saved to `models/trained/`

### 4. Test All Models

```bash
python ml/test_ml_models.py
```

This will test:
- Multi-language NLP
- Computer vision models
- Predictive analytics
- Model loading

---

## Integration with Live System

### Option 1: Use Integration Class

```python
from ml.integration_live_system import LiveSystemMLIntegration

# Initialize
ml_integration = LiveSystemMLIntegration({
    "models_dir": "models/trained",
    "data_dir": "data/historical"
})

# Enhance complaint processing
enhanced_complaint = await ml_integration.enhance_problem_detection(complaint)

# Predict severity
severity = await ml_integration.predict_severity_ml(problem)

# Analyze image damage
damage_analysis = await ml_integration.analyze_image_damage("path/to/image.jpg")
```

### Option 2: Direct Integration in live_ai_detector.py

See `ml/integrate_with_detector.py` for integration instructions.

---

## Module Structure

```
ml/
├── __init__.py
├── README.md                          # This file
│
├── Data Collection & Training
├── training_data_collector.py         # Collect historical data
├── model_trainer.py                   # Train ML models
├── train_all_models.py                 # Main training script
│
├── Computer Vision
├── cv_models.py                       # YOLOv8 damage detection
│
├── Natural Language Processing
├── multilang_nlp.py                   # Multi-language NLP (Hi/Mr/En)
│
├── Predictive Analytics
├── predictive_analytics.py            # Failure forecasting
│
├── Integration
├── integration_live_system.py         # Integration with live system
├── integrate_with_detector.py         # Integration guide
│
├── Data Pipeline
├── historical_data_pipeline.py        # Automated data collection
├── run_data_pipeline.py               # Run data pipeline
│
└── Testing
    └── test_ml_models.py              # Comprehensive test suite
```

---

## Usage Examples

### Multi-Language NLP

```python
from ml.multilang_nlp import MultiLanguageNLP

nlp = MultiLanguageNLP({"models_dir": "models/nlp_models"})

# Auto-detect language and analyze
text = "मुंबई में सड़क पर गड्ढा है"
sentiment = nlp.analyze_sentiment(text)
locations = nlp.extract_location(text)
problem = nlp.classify_problem(text)
```

### Computer Vision

```python
from ml.cv_models import DamageDetectionCV

cv = DamageDetectionCV({"models_dir": "models/cv_models"})

# Detect damage
detections = cv.detect_damage_yolo("image.jpg")
severity = cv.assess_severity_from_image("image.jpg", detections)
```

### Predictive Analytics

```python
from ml.predictive_analytics import PredictiveAnalytics

analytics = PredictiveAnalytics({"models_dir": "models/trained"})

# Predict failures
predictions = analytics.predict_failures(historical_data, forecast_days=30)

# Assess risk
risk = analytics.assess_risk(component_data)

# Optimize maintenance
schedule = analytics.optimize_maintenance_schedule(components)
```

---

## Data Collection Pipeline

The historical data pipeline collects data from multiple sources:

1. **Database** - Past problems, solutions, maintenance records
2. **Files** - JSON/CSV files in data directories
3. **Live System** - Recent cycle data

Run the pipeline:
```bash
python ml/run_data_pipeline.py
```

Data is saved to `data/historical/` for training.

---

## Model Training

Train all models:
```bash
python ml/train_all_models.py
```

Individual models can be trained using `model_trainer.py`:

```python
from ml.model_trainer import MLModelTrainer

trainer = MLModelTrainer({"models_dir": "models/trained"})

# Train specific model
results = trainer.train_problem_prediction_model(training_data)
```

---

## Testing

Run comprehensive tests:
```bash
python ml/test_ml_models.py
```

Tests include:
- ✅ Language detection accuracy
- ✅ Sentiment analysis in 3 languages
- ✅ Location extraction
- ✅ CV model initialization
- ✅ Predictive analytics
- ✅ Model loading

---

## Configuration

All modules use a common config structure:

```python
config = {
    "models_dir": "models/trained",      # Where models are stored
    "data_dir": "data/historical",       # Where data is stored
    "collection_interval_hours": 24       # Data collection frequency
}
```

---

## Next Steps

1. **Collect Real Data** - Run data pipeline to gather historical data
2. **Train Models** - Train on collected data
3. **Integrate** - Connect to live system
4. **Monitor** - Track model performance
5. **Retrain** - Periodically retrain with new data

---

## Troubleshooting

### Models Not Found
- Ensure models are trained: `python ml/train_all_models.py`
- Check `models/trained/` directory exists

### No Historical Data
- Run data pipeline: `python ml/run_data_pipeline.py`
- Check `data/historical/` directory

### CV Model Errors
- Install ultralytics: `pip install ultralytics`
- Check GPU availability for faster inference

### Multi-language Issues
- Install dependencies: `pip install langdetect googletrans`
- Some models may require internet for translation

---

## Support

For issues or questions:
1. Check test results: `python ml/test_ml_models.py`
2. Review logs in `logs/` directory
3. Check model metadata in `models/trained/training_metadata.json`

---

## Status: ✅ Ready for Production

All modules are implemented and ready for:
- Data collection
- Model training
- Integration with live system
- Testing and validation

🚀 **The foundation is complete for engineering perfection!**

