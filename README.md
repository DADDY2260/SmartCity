# City Network Monitor (CNM)

A comprehensive infrastructure monitoring system that collects, analyzes, and processes data from multiple sources to identify and track infrastructure issues in urban areas.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Git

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

5. **Run the application**
   ```bash
   python main.py
   ```

## 📁 Project Structure

```
CNM/
├── analysis/                    # Data analysis modules
├── api/                        # FastAPI application
├── config/                     # Configuration management
├── data_collection/            # Data collection modules
├── database/                   # Database layer
├── utils/                      # Utility modules
├── tests/                      # Test suite
├── docs/                       # Documentation
└── main.py                     # Main application entry point
```

## 🔧 Development

### File-by-File Development Approach

This project is designed for team development where each member works on different files independently. Each file contains detailed TODO comments explaining what needs to be implemented.

#### How to Work on a File:

1. **Read the entire file** - Understand every line of code
2. **Identify TODOs** - List all pending tasks in the file
3. **Implement features** - Complete TODOs one by one
4. **Test thoroughly** - Ensure everything works
5. **Document changes** - Update documentation
6. **Explain to team** - Share knowledge with your team

#### Current File Status:

- ✅ **social_media_collector.py** - Basic structure with TODOs
- ✅ **government_data_collector.py** - Basic structure with TODOs  
- ✅ **satellite_data_collector.py** - Basic structure with TODOs
- ✅ **sensor_data_collector.py** - Basic structure with TODOs
- ✅ **visual_data_collector.py** - Basic structure with TODOs
- ✅ **damage_detector.py** - Basic structure with TODOs
- ✅ **sentiment_analyzer.py** - Basic structure with TODOs
- ✅ **config_manager.py** - Configuration system with TODOs
- ✅ **database_manager.py** - Database layer with TODOs
- ✅ **models.py** - Database models with TODOs
- ✅ **app.py** - FastAPI application with TODOs
- ✅ **geo_utils.py** - Geographic utilities with TODOs
- ✅ **conftest.py** - Testing framework with TODOs

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_social_media_collector.py

# Run with coverage
pytest --cov=.
```

### API Documentation

Once the application is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📚 Documentation

- [Full Documentation](docs/README.md)
- [API Reference](docs/API.md)
- [Development Guide](docs/DEVELOPMENT.md)

## 🤝 Contributing

1. Choose a file to work on from the list above
2. Read and understand the entire file
3. Implement the TODOs in that file
4. Write tests for your implementation
5. Document your changes
6. Explain your implementation to the team

## 📋 TODO List

### High Priority
- [ ] API Client Implementation (social_media_collector.py)
- [ ] Database Models (database/models.py)
- [ ] Configuration System (config/config_manager.py)
- [ ] Basic API Endpoints (api/routes.py)
- [ ] Testing Framework (tests/)

### Medium Priority
- [ ] Geographic Utilities (utils/geo_utils.py)
- [ ] Data Validation (utils/validation_utils.py)
- [ ] File Processing (utils/file_utils.py)
- [ ] Advanced Analysis (analysis/)
- [ ] Performance Optimization

### Low Priority
- [ ] Advanced Features
- [ ] UI/UX Improvements
- [ ] Advanced Monitoring
- [ ] Scalability Features
- [ ] Advanced Analytics

## 🐛 Troubleshooting

### Common Issues

1. **Import errors**
   - Ensure virtual environment is activated
   - Check all dependencies are installed
   - Verify Python path

2. **Database connection errors**
   - Check PostgreSQL is running
   - Verify database credentials
   - Check network connectivity

3. **API key errors**
   - Verify API keys are set in .env
   - Check API key permissions
   - Verify rate limits

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

For questions and support:
- Create an issue on GitHub
- Contact the development team
- Check the documentation
- Review the code comments 