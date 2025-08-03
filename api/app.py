"""
Main FastAPI application for CNM Project
Handles application setup, middleware, and configuration
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import time
import uuid
from typing import Dict, Any
from loguru import logger

from .routes import router as api_router
from config.config_manager import ConfigManager

# Initialize configuration
config_manager = ConfigManager()

def create_app() -> FastAPI:
    """
    Create and configure FastAPI application
    
    TODO: Add the following features:
    1. Rate limiting middleware
    2. Authentication middleware
    3. Request/response logging
    4. Health check endpoints
    5. API documentation customization
    """
    
    app = FastAPI(
        title="City Network Monitor API",
        description="API for monitoring and analyzing city infrastructure issues",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config_manager.get_setting("api.cors_origins", ["*"]),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add trusted host middleware
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # TODO: Configure based on environment
    )
    
    # Add custom middleware for request logging
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """
        Log all incoming requests with timing information
        
        TODO: Implement the following features:
        1. Request ID generation
        2. Performance metrics collection
        3. Error tracking
        4. User agent logging
        5. IP address tracking
        """
        request_id = str(uuid.uuid4())
        start_time = time.time()
        
        # Log request details
        logger.info(f"Request {request_id}: {request.method} {request.url}")
        
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            # Log response details
            logger.info(f"Response {request_id}: {response.status_code} ({process_time:.3f}s)")
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            logger.error(f"Error {request_id}: {str(e)} ({process_time:.3f}s)")
            raise
    
    # Add exception handlers
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        """
        Handle HTTP exceptions
        
        TODO: Implement the following features:
        1. Custom error response formats
        2. Error categorization
        3. Error reporting to external services
        4. User-friendly error messages
        5. Error tracking and analytics
        """
        logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}")
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.status_code,
                    "message": exc.detail,
                    "type": "http_exception"
                }
            }
        )
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """
        Handle request validation errors
        
        TODO: Implement the following features:
        1. Detailed validation error messages
        2. Field-specific error reporting
        3. Validation error categorization
        4. Client-friendly error messages
        5. Validation error tracking
        """
        logger.error(f"Validation Error: {exc.errors()}")
        
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": 422,
                    "message": "Request validation failed",
                    "type": "validation_error",
                    "details": exc.errors()
                }
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """
        Handle general exceptions
        
        TODO: Implement the following features:
        1. Exception categorization
        2. Error reporting to monitoring services
        3. Graceful error handling
        4. Error recovery mechanisms
        5. Error analytics and tracking
        """
        logger.error(f"Unhandled Exception: {str(exc)}")
        
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": 500,
                    "message": "Internal server error",
                    "type": "internal_error"
                }
            }
        )
    
    # Include API routes
    app.include_router(api_router, prefix="/api/v1")
    
    # Add health check endpoint
    @app.get("/health")
    async def health_check() -> Dict[str, Any]:
        """
        Health check endpoint
        
        TODO: Implement the following features:
        1. Database connectivity check
        2. External service health checks
        3. System resource monitoring
        4. Performance metrics
        5. Detailed health status reporting
        """
        return {
            "status": "healthy",
            "timestamp": time.time(),
            "version": "1.0.0",
            "services": {
                "database": "healthy",  # TODO: Add actual health checks
                "api": "healthy",
                "data_collection": "healthy"
            }
        }
    
    # Add root endpoint
    @app.get("/")
    async def root() -> Dict[str, Any]:
        """
        Root endpoint with API information
        
        TODO: Implement the following features:
        1. API usage statistics
        2. Service status information
        3. Documentation links
        4. Version information
        5. Service capabilities
        """
        return {
            "name": "City Network Monitor API",
            "version": "1.0.0",
            "description": "API for monitoring and analyzing city infrastructure issues",
            "endpoints": {
                "docs": "/docs",
                "health": "/health",
                "api": "/api/v1"
            }
        }
    
    return app

# Create the application instance
app = create_app()

# Startup event
@app.on_event("startup")
async def startup_event():
    """
    Application startup event
    
    TODO: Implement the following features:
    1. Database connection initialization
    2. External service connections
    3. Configuration validation
    4. Background task startup
    5. Service registration
    """
    logger.info("Starting City Network Monitor API...")
    
    # Validate configuration
    if not config_manager.validate_config():
        logger.error("Configuration validation failed")
        raise RuntimeError("Invalid configuration")
    
    # TODO: Initialize database connections
    # TODO: Initialize external service connections
    # TODO: Start background tasks
    
    logger.info("City Network Monitor API started successfully")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """
    Application shutdown event
    
    TODO: Implement the following features:
    1. Graceful connection cleanup
    2. Background task shutdown
    3. Resource cleanup
    4. Service deregistration
    5. Logging cleanup
    """
    logger.info("Shutting down City Network Monitor API...")
    
    # TODO: Close database connections
    # TODO: Stop background tasks
    # TODO: Cleanup resources
    
    logger.info("City Network Monitor API shutdown complete") 