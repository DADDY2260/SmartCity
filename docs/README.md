# City Network Monitor (CNM) - Project Documentation

## Overview

City Network Monitor (CNM) is a comprehensive infrastructure monitoring system that collects, analyzes, and processes data from multiple sources to identify and track infrastructure issues in urban areas.

## Project Structure

```
CNM/
├── analysis/                    # Data analysis modules
│   ├── damage_detector.py      # Infrastructure damage detection
│   └── sentiment_analyzer.py   # Sentiment analysis for social media
├── api/                        # FastAPI application
│   ├── app.py                  # Main FastAPI app
│   └── routes.py               # API routes
├── config/                     # Configuration management
│   ├── config_manager.py       # Configuration manager
│   └── settings.py             # Environment settings
├── data_collection/            # Data collection modules
│   ├── government_data_collector.py
│   ├── satellite_data_collector.py
│   ├── sensor_data_collector.py
│   ├── social_media_collector.py
│   └── visual_data_collector.py
├── database/                   # Database layer
│   ├── database_manager.py     # Database connection management
│   ├── models.py               # SQLAlchemy models
│   └── repositories.py         # Data access layer
├── utils/                      # Utility modules
│   ├── geo_utils.py           # Geographic utilities
│   ├── text_utils.py          # Text processing utilities
│   └── file_utils.py          # File handling utilities
├── tests/                      # Test suite
│   ├── conftest.py            # Pytest configuration
│   └── test_*.py              # Test modules
├── docs/                       # Documentation
├── data/                       # Data storage
├── logs/                       # Application logs
├── main.py                     # Main application entry point
└── requirements.txt            # Python dependencies
```

## Architecture

### Data Collection Layer
- **Social Media Collector**: Monitors Twitter, Reddit, Facebook, and other platforms
- **Satellite Data Collector**: Processes satellite imagery for infrastructure analysis
- **Government Data Collector**: Fetches official government data sources
- **Sensor Data Collector**: Handles IoT sensor data from traffic, air quality, and other sensors
- **Visual Data Collector**: Processes camera feeds and visual data

### Analysis Layer
- **Damage Detector**: Uses computer vision and ML to detect infrastructure damage
- **Sentiment Analyzer**: Analyzes social media sentiment for infrastructure issues

### Database Layer
- **Models**: SQLAlchemy models for all data types
- **Repositories**: Data access layer with CRUD operations
- **Database Manager**: Connection pooling and migration management

### API Layer
- **FastAPI Application**: RESTful API with automatic documentation
- **Middleware**: CORS, authentication, rate limiting
- **Error Handling**: Comprehensive error handling and logging

## Getting Started

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Redis (optional, for caching)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd CNM
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Set up database**
   ```bash
   # Create PostgreSQL database
   createdb cnm_db
   
   # Run migrations (when implemented)
   python -m alembic upgrade head
   ```

6. **Run the application**
   ```bash
   python main.py
   ```

## Configuration

### Environment Variables

```bash
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=cnm_db
DB_USER=postgres
DB_PASSWORD=password

# API
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Social Media APIs
TWITTER_API_KEY=your_twitter_api_key
TWITTER_API_SECRET=your_twitter_api_secret
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret

# Satellite APIs
NASA_API_KEY=your_nasa_api_key
ESA_API_KEY=your_esa_api_key

# Government APIs
DATA_GOV_API_KEY=your_data_gov_api_key

# Sensor Configuration
MQTT_BROKER=localhost
MQTT_PORT=1883
```

### Configuration Files

The project uses a hierarchical configuration system:

- `config/settings.json`: Main configuration file
- Environment variables: Override configuration values
- `config/settings.py`: Environment-specific settings

## API Documentation

### Base URL
```
http://localhost:8000
```

### Endpoints

#### Health Check
```
GET /health
```

#### Infrastructure Issues
```
GET /api/v1/issues
POST /api/v1/issues
GET /api/v1/issues/{issue_id}
PUT /api/v1/issues/{issue_id}
DELETE /api/v1/issues/{issue_id}
```

#### Social Media Posts
```
GET /api/v1/posts
GET /api/v1/posts/{post_id}
GET /api/v1/posts/platform/{platform}
```

#### Sensor Data
```
GET /api/v1/sensors
GET /api/v1/sensors/{sensor_id}
GET /api/v1/sensors/{sensor_id}/data
```

#### Analysis Results
```
GET /api/v1/analysis
GET /api/v1/analysis/{analysis_id}
POST /api/v1/analysis/sentiment
POST /api/v1/analysis/damage
```

### Interactive Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Data Models

### Infrastructure Issue
```python
{
    "id": 1,
    "title": "Large pothole on Main Street",
    "description": "Deep pothole causing traffic issues",
    "problem_type": "pothole",
    "severity": "high",
    "status": "reported",
    "latitude": 37.7749,
    "longitude": -122.4194,
    "address": "Main Street, San Francisco, CA",
    "source_type": "social_media",
    "reported_at": "2024-01-01T12:00:00Z"
}
```

### Social Media Post
```python
{
    "id": 1,
    "platform": "twitter",
    "text": "Huge pothole on Main Street!",
    "sentiment_score": -0.8,
    "problem_type": "pothole",
    "latitude": 37.7749,
    "longitude": -122.4194,
    "posted_at": "2024-01-01T12:00:00Z"
}
```

### Sensor Data
```python
{
    "id": 1,
    "sensor_id": "traffic_sensor_01",
    "sensor_type": "traffic",
    "measurement_value": 45.5,
    "measurement_unit": "vehicles_per_minute",
    "recorded_at": "2024-01-01T12:00:00Z"
}
```

## Development

### Code Style
- Follow PEP 8 guidelines
- Use type hints
- Write docstrings for all functions
- Use meaningful variable names

### Testing
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_social_media_collector.py

# Run with coverage
pytest --cov=.

# Run integration tests
pytest tests/integration/
```

### Adding New Features

1. **Create feature branch**
   ```bash
   git checkout -b feature/new-feature
   ```

2. **Implement feature**
   - Add code with tests
   - Update documentation
   - Add type hints

3. **Run tests**
   ```bash
   pytest
   ```

4. **Submit pull request**

### Database Migrations

When adding new models or modifying existing ones:

1. **Generate migration**
   ```bash
   alembic revision --autogenerate -m "Description of changes"
   ```

2. **Apply migration**
   ```bash
   alembic upgrade head
   ```

## Deployment

### Docker Deployment

1. **Build image**
   ```bash
   docker build -t cnm .
   ```

2. **Run container**
   ```bash
   docker run -p 8000:8000 cnm
   ```

### Production Deployment

1. **Set up production database**
2. **Configure environment variables**
3. **Set up reverse proxy (nginx)**
4. **Configure SSL certificates**
5. **Set up monitoring and logging**

## Monitoring and Logging

### Logging
- Application logs: `logs/cnm.log`
- Error logs: `logs/error.log`
- Access logs: `logs/access.log`

### Monitoring
- Health checks: `/health`
- Metrics: `/metrics` (when implemented)
- Performance monitoring: Application Insights

## Troubleshooting

### Common Issues

1. **Database connection errors**
   - Check database credentials
   - Verify database is running
   - Check network connectivity

2. **API key errors**
   - Verify API keys are set correctly
   - Check API key permissions
   - Verify rate limits

3. **Import errors**
   - Check virtual environment is activated
   - Verify all dependencies are installed
   - Check Python path

### Debug Mode

Enable debug mode for detailed logging:

```bash
export CNM_DEBUG=true
python main.py
```

## Contributing

### Development Workflow

1. **Understand the codebase**
   - Read this documentation
   - Review existing code
   - Understand the architecture

2. **Choose a file to work on**
   - Each file has detailed TODOs
   - Start with simpler files first
   - Ask for help when needed

3. **Implement features**
   - Follow the TODO comments
   - Write tests for new code
   - Update documentation

4. **Explain to team**
   - Document your changes
   - Explain the implementation
   - Share knowledge with team

### File-by-File Development

Each team member should:

1. **Read the entire file** - Understand every line
2. **Identify TODOs** - List all pending tasks
3. **Implement features** - Complete TODOs one by one
4. **Test thoroughly** - Ensure everything works
5. **Document changes** - Update documentation
6. **Explain to team** - Share knowledge

## TODO List by Priority

### High Priority
1. **API Client Implementation** (social_media_collector.py)
2. **Database Models** (database/models.py)
3. **Configuration System** (config/config_manager.py)
4. **Basic API Endpoints** (api/routes.py)
5. **Testing Framework** (tests/)

### Medium Priority
1. **Geographic Utilities** (utils/geo_utils.py)
2. **Data Validation** (utils/validation_utils.py)
3. **File Processing** (utils/file_utils.py)
4. **Advanced Analysis** (analysis/)
5. **Performance Optimization**

### Low Priority
1. **Advanced Features**
2. **UI/UX Improvements**
3. **Advanced Monitoring**
4. **Scalability Features**
5. **Advanced Analytics**

## Support

For questions and support:
- Create an issue on GitHub
- Contact the development team
- Check the documentation
- Review the code comments

## License

This project is licensed under the MIT License - see the LICENSE file for details. 