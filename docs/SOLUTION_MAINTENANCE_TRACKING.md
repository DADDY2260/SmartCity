# Solution and Maintenance Tracking Implementation

## Overview

This document describes how solutions and maintenance records are now tracked for ML training.

## Solution Tracking

### Solution Format

Solutions are now generated with all fields needed by the ML collector:

**Required Fields:**
- `timestamp` / `created_at`: When solution was created
- `solution_type` / `type`: Type of solution
- `problem_type` / `category`: Problem it addresses
- `cost` / `estimated_cost`: Cost in rupees (numeric)
- `implementation_days` / `duration`: Implementation time in days (numeric)
- `timeline`: Implementation time as string (e.g., "4-8 weeks")
- `success_rate`: Expected success rate (default 0.7)
- `resolution_time_hours`: Estimated resolution time
- `recurrence_within_30_days`: Whether problem recurred (tracked over time)

### Where Solutions are Stored

1. **In Memory**: `live_system.latest_solutions` - For API access
2. **In Files**: `data/solutions/solutions_YYYYMMDD_HHMMSS.json` - For ML collection

### How Solutions are Saved

Solutions are automatically saved to files when generated:
- Location: `data/solutions/`
- Format: JSON array of solution objects
- Naming: `solutions_YYYYMMDD_HHMMSS.json`

## Maintenance Tracking

### Maintenance Record Format

When a solution is implemented, a maintenance record is created:

**Required Fields:**
- `timestamp` / `created_at`: When maintenance was performed
- `maintenance_type` / `type`: Type of maintenance
- `component` / `infrastructure_type`: What was maintained
- `cost` / `estimated_cost`: Cost in rupees
- `duration_hours` / `duration`: Duration in hours
- `solution_id`: ID of the solution that was implemented
- `problem_id`: ID of the problem it addressed
- `location`: Where maintenance was performed
- `status`: Status (implemented, completed, failed)
- `days_since_last_maintenance`: Days since last maintenance (calculated)
- `failure_within_30_days`: Whether failure occurred (tracked over time)

### Where Maintenance is Stored

1. **In Memory**: `live_system.latest_maintenance` - For API access
2. **In Files**: `data/maintenance/maintenance_YYYYMMDD_HHMMSS.json` - For ML collection

### How to Track Maintenance

When a solution is implemented, call:

```python
await live_system._track_maintenance(solution, status="implemented")
```

**Status Options:**
- `"implemented"`: Solution has been implemented
- `"completed"`: Maintenance work is completed
- `"failed"`: Maintenance failed or solution didn't work

## Data Collection

### Automatic Collection

The ML training pipeline automatically collects:
1. **Solutions**: From `data/solutions/` directory
2. **Maintenance**: From `data/maintenance/` directory

### Manual Collection

To collect data manually:

```python
from ml.historical_data_pipeline import HistoricalDataPipeline

pipeline = HistoricalDataPipeline(config)
file_data = await pipeline.collect_from_files()

solutions_df = file_data['solutions']
maintenance_df = file_data['maintenance']
```

## Usage Examples

### Example 1: Solution is Generated

```python
# Solution is automatically saved when generated in live_system
# No action needed - it's saved to data/solutions/
```

### Example 2: Solution is Implemented

```python
# When a solution is implemented, track it as maintenance
solution = {
    'id': 'SOL_001',
    'solution_type': 'road_repair',
    'problem_type': 'pothole',
    'cost': 50000,
    'implementation_days': 7,
    # ... other fields
}

# Track maintenance
await live_system._track_maintenance(solution, status="implemented")
```

### Example 3: Maintenance Completed

```python
# When maintenance work is done
await live_system._track_maintenance(solution, status="completed")
```

### Example 4: Check for Failures

```python
# After 30 days, check if problem recurred
# Update maintenance record if failure occurred
maintenance_record['failure_within_30_days'] = 1  # or 0
```

## Integration with ML Training

### Training Pipeline

When you run:

```bash
python ml/train_all_models.py
```

The pipeline will:
1. Load saved training data
2. Collect solutions from `data/solutions/`
3. Collect maintenance from `data/maintenance/`
4. Train models if enough data is available

### Required Data Counts

- **Solutions**: Need at least 2 samples to train `solution_effectiveness` model
- **Maintenance**: Need at least 2 samples to train `maintenance_scheduling` model

## File Structure

```
data/
├── solutions/
│   ├── solutions_20251119_120000.json
│   ├── solutions_20251119_130000.json
│   └── ...
└── maintenance/
    ├── maintenance_20251119_120000.json
    ├── maintenance_20251119_130000.json
    └── ...
```

## Next Steps

1. **Run Live System**: Solutions will be automatically saved
2. **Track Maintenance**: Call `_track_maintenance()` when solutions are implemented
3. **Train Models**: Run training pipeline to use collected data
4. **Monitor Results**: Check model accuracy improves with more data

## Troubleshooting

### Solutions Not Being Collected?

1. Check if `data/solutions/` directory exists
2. Verify solutions are being saved (check logs)
3. Ensure solution format includes all required fields

### Maintenance Not Being Collected?

1. Check if `data/maintenance/` directory exists
2. Verify `_track_maintenance()` is being called
3. Ensure maintenance format includes all required fields

### Models Still Not Training?

1. Check data counts: Need at least 2 samples each
2. Verify data format matches expected schema
3. Check training logs for specific errors

