"""
Enterprise-Grade API Application

This module provides a comprehensive FastAPI-based REST API with advanced features:
- Advanced routing and middleware
- JWT authentication and authorization
- Rate limiting and DDoS protection
- Comprehensive error handling and validation
- Performance monitoring and metrics
- API documentation and OpenAPI specification
- Caching and optimization
- Security headers and CORS
- Health checks and monitoring
"""

from fastapi import FastAPI, HTTPException, Depends, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.encoders import jsonable_encoder
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
import asyncio
import time
import json
import hashlib
import jwt
import redis
import pickle
from typing import Dict, Any, Optional, List, Union, Callable
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
import logging
import statistics
from collections import defaultdict, deque
import threading
import psutil
import os
from pathlib import Path
from loguru import logger
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge, Summary
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.redis import RedisIntegration

# Import data collection modules
from data_collection.government_data_collector import GovernmentDataCollector
from data_collection.satellite_data_collector import SatelliteDataCollector
from data_collection.sensor_data_collector import SensorDataCollector
from data_collection.social_media_collector import SocialMediaCollector
from data_collection.visual_data_collector import VisualDataCollector

# Import analysis modules
from analysis.damage_detector import DamageDetector
from analysis.sentiment_analyzer import SentimentAnalyzer

# Import solution modules
from solutions.solution_generator import SolutionGenerator
from solutions.sustainability_analyzer import SustainabilityAnalyzer

# Import simulation modules
from simulation.city_simulator import CitySimulator
from simulation.infrastructure_optimizer import InfrastructureOptimizer
from simulation.performance_evaluator import PerformanceEvaluator
from simulation.scenario_analyzer import ScenarioAnalyzer

# Import configuration and database
from config.config_manager import get_config_manager
from database.database_manager import get_database_manager

# Prometheus metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('http_request_duration_seconds', 'HTTP request latency')
ACTIVE_CONNECTIONS = Gauge('http_active_connections', 'Number of active HTTP connections')
ERROR_COUNT = Counter('http_errors_total', 'Total HTTP errors', ['method', 'endpoint', 'error_type'])

# Security configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Rate limiting configuration
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX_REQUESTS = 100  # requests per window

@dataclass
class APIRequest:
    """API request information for tracking."""
    request_id: str
    method: str
    endpoint: str
    client_ip: str
    user_agent: str
    timestamp: datetime
    user_id: Optional[str] = None
    processing_time: Optional[float] = None
    status_code: Optional[int] = None
    error_message: Optional[str] = None

@dataclass
class APIResponse:
    """Standardized API response format."""
    success: bool
    data: Optional[Any] = None
    message: str = ""
    error_code: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    request_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class RateLimitInfo:
    """Rate limiting information for a client."""
    client_id: str
    request_count: int = 0
    window_start: datetime = field(default_factory=datetime.now)
    blocked_until: Optional[datetime] = None

class RateLimiter:
    """Advanced rate limiting with IP-based and user-based limits."""
    
    def __init__(self, window_size: int = 60, max_requests: int = 100):
        """Initialize rate limiter."""
        self.window_size = window_size
        self.max_requests = max_requests
        self.client_limits: Dict[str, RateLimitInfo] = {}
        self.lock = threading.Lock()
        self.cleanup_interval = 300  # 5 minutes
        self.last_cleanup = datetime.now()
    
    def is_allowed(self, client_id: str) -> bool:
        """Check if request is allowed for client."""
        now = datetime.now()
        
        with self.lock:
            # Cleanup old entries periodically
            if (now - self.last_cleanup).seconds > self.cleanup_interval:
                self._cleanup_expired()
                self.last_cleanup = now
            
            # Get or create client info
            if client_id not in self.client_limits:
                self.client_limits[client_id] = RateLimitInfo(client_id=client_id)
            
            client_info = self.client_limits[client_id]
            
            # Check if client is blocked
            if client_info.blocked_until and now < client_info.blocked_until:
                return False
            
            # Check if window has expired
            if (now - client_info.window_start).seconds > self.window_size:
                client_info.request_count = 0
                client_info.window_start = now
            
            # Check request count
            if client_info.request_count >= self.max_requests:
                # Block client for window duration
                client_info.blocked_until = now + timedelta(seconds=self.window_size)
                return False
            
            # Increment request count
            client_info.request_count += 1
            return True
    
    def _cleanup_expired(self):
        """Clean up expired rate limit entries."""
        now = datetime.now()
        expired_clients = []
        
        for client_id, client_info in self.client_limits.items():
            if (now - client_info.window_start).seconds > self.window_size * 2:
                expired_clients.append(client_id)
        
        for client_id in expired_clients:
            del self.client_limits[client_id]
    
    def get_client_info(self, client_id: str) -> Optional[RateLimitInfo]:
        """Get rate limiting information for a client."""
        with self.lock:
            return self.client_limits.get(client_id)

class AuthenticationManager:
    """JWT-based authentication and authorization manager."""
    
    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        """Initialize authentication manager."""
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.token_blacklist = set()
        self.blacklist_lock = threading.Lock()
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token."""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=15)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token and return payload."""
        try:
            # Check if token is blacklisted
            with self.blacklist_lock:
                if token in self.token_blacklist:
                    return None
            
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.PyJWTError:
            return None
    
    def blacklist_token(self, token: str):
        """Add token to blacklist."""
        with self.blacklist_lock:
            self.token_blacklist.add(token)
    
    def cleanup_expired_tokens(self):
        """Clean up expired tokens from blacklist."""
        # In a production system, you'd want to store blacklisted tokens
        # in Redis with TTL instead of in-memory
        pass

class APIMiddleware:
    """Custom middleware for request processing and monitoring."""
    
    def __init__(self, app: FastAPI):
        """Initialize middleware."""
        self.app = app
        self.request_history = deque(maxlen=1000)
        self.performance_metrics = defaultdict(list)
    
    async def __call__(self, scope, receive, send):
        """Process request through middleware."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Generate request ID
        request_id = hashlib.md5(f"{time.time()}{scope['client']}".encode()).hexdigest()
        
        # Create request info
        request_info = APIRequest(
            request_id=request_id,
            method=scope["method"],
            endpoint=scope["path"],
            client_ip=scope["client"][0] if scope["client"] else "unknown",
            user_agent=dict(scope["headers"]).get(b"user-agent", b"").decode(),
            timestamp=datetime.now()
        )
        
        # Track active connections
        ACTIVE_CONNECTIONS.inc()
        
        start_time = time.time()
        
        try:
            # Process request
            await self.app(scope, receive, send)
            
            # Update metrics
            processing_time = time.time() - start_time
            request_info.processing_time = processing_time
            request_info.status_code = 200
            
            REQUEST_COUNT.labels(method=scope["method"], endpoint=scope["path"], status="200").inc()
            REQUEST_LATENCY.observe(processing_time)
            
        except Exception as e:
            # Handle errors
            processing_time = time.time() - start_time
            request_info.processing_time = processing_time
            request_info.status_code = 500
            request_info.error_message = str(e)
            
            REQUEST_COUNT.labels(method=scope["method"], endpoint=scope["path"], status="500").inc()
            ERROR_COUNT.labels(method=scope["method"], endpoint=scope["path"], error_type="exception").inc()
            
            logger.error(f"Request processing error: {e}")
            raise
        
        finally:
            # Decrement active connections
            ACTIVE_CONNECTIONS.dec()
            
            # Store request info
            self.request_history.append(request_info)
            
            # Update performance metrics
            if request_info.processing_time:
                self.performance_metrics[scope["path"]].append(request_info.processing_time)
                
                # Keep only recent metrics
                if len(self.performance_metrics[scope["path"]]) > 100:
                    self.performance_metrics[scope["path"]] = self.performance_metrics[scope["path"]][-100:]

class HealthChecker:
    """Comprehensive health checking for all system components."""
    
    def __init__(self):
        """Initialize health checker."""
        self.health_status = {
            "status": "healthy",
            "timestamp": datetime.now(),
            "components": {},
            "system": {}
        }
    
    async def check_health(self) -> Dict[str, Any]:
        """Perform comprehensive health check."""
        try:
            # Check system resources
            self._check_system_health()
            
            # Check database health
            await self._check_database_health()
            
            # Check external services
            await self._check_external_services()
            
            # Update overall status
            self._update_overall_status()
            
            # Update timestamp
            self.health_status["timestamp"] = datetime.now()
            
            return self.health_status
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            self.health_status["status"] = "unhealthy"
            self.health_status["error"] = str(e)
            return self.health_status
    
    def _check_system_health(self):
        """Check system resource health."""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('/')
            
            # Network I/O
            network = psutil.net_io_counters()
            
            self.health_status["system"] = {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available": memory.available,
                "disk_percent": disk.percent,
                "disk_free": disk.free,
                "network_bytes_sent": network.bytes_sent,
                "network_bytes_recv": network.bytes_recv
            }
            
            # Check thresholds
            if cpu_percent > 80 or memory.percent > 80 or disk.percent > 90:
                self.health_status["components"]["system"] = "warning"
            else:
                self.health_status["components"]["system"] = "healthy"
                
        except Exception as e:
            logger.error(f"System health check failed: {e}")
            self.health_status["components"]["system"] = "error"
    
    async def _check_database_health(self):
        """Check database health."""
        try:
            db_manager = get_database_manager()
            metrics = db_manager.get_performance_metrics()
            
            # Check connection pool health
            pool_metrics = metrics.get("connection_pool", {})
            if pool_metrics.get("active_connections", 0) > 0:
                self.health_status["components"]["database"] = "healthy"
            else:
                self.health_status["components"]["database"] = "warning"
                
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            self.health_status["components"]["database"] = "error"
    
    async def _check_external_services(self):
        """Check external service health."""
        # This would check external APIs, databases, etc.
        # For now, we'll mark as healthy
        self.health_status["components"]["external_services"] = "healthy"
    
    def _update_overall_status(self):
        """Update overall health status."""
        component_statuses = list(self.health_status["components"].values())
        
        if "error" in component_statuses:
            self.health_status["status"] = "unhealthy"
        elif "warning" in component_statuses:
            self.health_status["status"] = "warning"
        else:
            self.health_status["status"] = "healthy"

# Initialize components
auth_manager = AuthenticationManager(SECRET_KEY, ALGORITHM)
rate_limiter = RateLimiter(RATE_LIMIT_WINDOW, RATE_LIMIT_MAX_REQUESTS)
health_checker = HealthChecker()

# Security scheme
security = HTTPBearer()

# Create FastAPI application
app = FastAPI(
    title="City Network Monitor API",
    description="Enterprise-grade API for infrastructure monitoring and analysis",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Custom middleware
api_middleware = APIMiddleware(app)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Dependency functions
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Get current authenticated user."""
    token = credentials.credentials
    payload = auth_manager.verify_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return payload

async def check_rate_limit(request: Request) -> bool:
    """Check rate limiting for request."""
    client_id = request.client.host if request.client else "unknown"
    
    if not rate_limiter.is_allowed(client_id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )
    
    return True

def create_api_response(data: Any = None, message: str = "", success: bool = True, 
                       error_code: Optional[str] = None, request_id: Optional[str] = None) -> APIResponse:
    """Create standardized API response."""
    return APIResponse(
        success=success,
        data=data,
        message=message,
        error_code=error_code,
        request_id=request_id
    )

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(create_api_response(
            message=exc.detail,
            success=False,
            error_code=f"HTTP_{exc.status_code}"
        ))
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}")
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=jsonable_encoder(create_api_response(
            message="Internal server error",
            success=False,
            error_code="INTERNAL_ERROR"
        ))
    )

# Health check endpoints
@app.get("/health", tags=["Health"])
async def health_check():
    """Basic health check endpoint."""
    return create_api_response(
        data={"status": "healthy", "timestamp": datetime.now().isoformat()},
        message="Service is healthy"
    )

@app.get("/health/detailed", tags=["Health"])
async def detailed_health_check():
    """Detailed health check endpoint."""
    health_data = await health_checker.check_health()
    return create_api_response(
        data=health_data,
        message="Detailed health check completed"
    )

@app.get("/metrics", tags=["Monitoring"])
async def get_metrics():
    """Get Prometheus metrics."""
    return StreamingResponse(
        prometheus_client.generate_latest(),
        media_type="text/plain"
    )

# Authentication endpoints
@app.post("/auth/login", tags=["Authentication"])
async def login(username: str, password: str):
    """User login endpoint."""
    # In production, validate against database
    if username == "admin" and password == "admin":
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = auth_manager.create_access_token(
            data={"sub": username}, expires_delta=access_token_expires
        )
        
        return create_api_response(
            data={"access_token": access_token, "token_type": "bearer"},
            message="Login successful"
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

@app.post("/auth/logout", tags=["Authentication"])
async def logout(token: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """User logout endpoint."""
    auth_manager.blacklist_token(token)
    return create_api_response(message="Logout successful")

# Data collection endpoints
@app.get("/data/collect", tags=["Data Collection"])
async def collect_all_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Collect data from all sources."""
    try:
        # Initialize collectors
        gov_collector = GovernmentDataCollector({})
        sat_collector = SatelliteDataCollector({})
        sen_collector = SensorDataCollector({})
        soc_collector = SocialMediaCollector({})
        vis_collector = VisualDataCollector({})
        
        # Collect data
        gov_data = await gov_collector.get_latest_data()
        sat_data = await sat_collector.get_latest_data()
        sen_data = await sen_collector.get_latest_data()
        soc_data = await soc_collector.get_latest_data()
        vis_data = await vis_collector.get_latest_data()
        
        # Combine data
        all_data = {
            "government": gov_data,
            "satellite": sat_data,
            "sensor": sen_data,
            "social_media": soc_data,
            "visual": vis_data,
            "collection_timestamp": datetime.now().isoformat()
        }
        
        return create_api_response(
            data=all_data,
            message="Data collection completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Data collection failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Data collection failed: {str(e)}"
        )

@app.get("/data/government", tags=["Data Collection"])
async def get_government_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Get government data."""
    try:
        collector = GovernmentDataCollector({})
        data = await collector.get_latest_data()
        
        return create_api_response(
            data=data,
            message="Government data retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Government data retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Government data retrieval failed: {str(e)}"
        )

@app.get("/data/satellite", tags=["Data Collection"])
async def get_satellite_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Get satellite data."""
    try:
        collector = SatelliteDataCollector({})
        data = await collector.get_latest_data()
        
        return create_api_response(
            data=data,
            message="Satellite data retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Satellite data retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Satellite data retrieval failed: {str(e)}"
        )

@app.get("/data/sensor", tags=["Data Collection"])
async def get_sensor_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Get sensor data."""
    try:
        collector = SensorDataCollector({})
        data = await collector.get_latest_data()
        
        return create_api_response(
            data=data,
            message="Sensor data retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Sensor data retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sensor data retrieval failed: {str(e)}"
        )

@app.get("/data/social-media", tags=["Data Collection"])
async def get_social_media_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Get social media data."""
    try:
        collector = SocialMediaCollector({})
        data = await collector.get_latest_data()
        
        return create_api_response(
            data=data,
            message="Social media data retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Social media data retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Social media data retrieval failed: {str(e)}"
        )

@app.get("/data/visual", tags=["Data Collection"])
async def get_visual_data(
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Get visual data."""
    try:
        collector = VisualDataCollector({})
        data = await collector.get_latest_data()
        
        return create_api_response(
            data=data,
            message="Visual data retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Visual data retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Visual data retrieval failed: {str(e)}"
        )

# Analysis endpoints
@app.post("/analysis/damage", tags=["Analysis"])
async def analyze_damage(
    image_data: bytes,
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Analyze infrastructure damage from image."""
    try:
        detector = DamageDetector({})
        result = detector.detect_damage(image_data)
        
        return create_api_response(
            data=result,
            message="Damage analysis completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Damage analysis failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Damage analysis failed: {str(e)}"
        )

@app.post("/analysis/sentiment", tags=["Analysis"])
async def analyze_sentiment(
    text_data: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Analyze sentiment from text data."""
    try:
        analyzer = SentimentAnalyzer({})
        result = analyzer.analyze_sentiment(text_data)
        
        return create_api_response(
            data=result,
            message="Sentiment analysis completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Sentiment analysis failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sentiment analysis failed: {str(e)}"
        )

# Solution endpoints
@app.post("/solutions/generate", tags=["Solutions"])
async def generate_solutions(
    problem_description: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Generate solutions for infrastructure problems."""
    try:
        generator = SolutionGenerator({})
        solutions = generator.generate_solutions(problem_description)
        
        return create_api_response(
            data=solutions,
            message="Solutions generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Solution generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Solution generation failed: {str(e)}"
        )

@app.post("/solutions/sustainability", tags=["Solutions"])
async def analyze_sustainability(
    solution_data: Dict[str, Any],
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Analyze sustainability of proposed solutions."""
    try:
        analyzer = SustainabilityAnalyzer({})
        result = analyzer.analyze_sustainability(solution_data)
        
        return create_api_response(
            data=result,
            message="Sustainability analysis completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Sustainability analysis failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sustainability analysis failed: {str(e)}"
        )

# Simulation endpoints
@app.post("/simulation/city", tags=["Simulation"])
async def run_city_simulation(
    parameters: Dict[str, Any],
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Run city infrastructure simulation."""
    try:
        simulator = CitySimulator({})
        result = simulator.run_simulation(parameters)
        
        return create_api_response(
            data=result,
            message="City simulation completed successfully"
        )
        
    except Exception as e:
        logger.error(f"City simulation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"City simulation failed: {str(e)}"
        )

@app.post("/simulation/optimize", tags=["Simulation"])
async def optimize_infrastructure(
    current_state: Dict[str, Any],
    current_user: Dict[str, Any] = Depends(get_current_user),
    rate_limit: bool = Depends(check_rate_limit)
):
    """Optimize infrastructure configuration."""
    try:
        optimizer = InfrastructureOptimizer({})
        result = optimizer.optimize(current_state)
        
        return create_api_response(
            data=result,
            message="Infrastructure optimization completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Infrastructure optimization failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Infrastructure optimization failed: {str(e)}"
        )

# Monitoring and metrics endpoints
@app.get("/monitoring/performance", tags=["Monitoring"])
async def get_performance_metrics(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get API performance metrics."""
    try:
        # Get database performance metrics
        db_manager = get_database_manager()
        db_metrics = db_manager.get_performance_metrics()
        
        # Get API performance metrics
        api_metrics = {
            "request_history_size": len(api_middleware.request_history),
            "performance_metrics": dict(api_middleware.performance_metrics),
            "rate_limiting": {
                "active_clients": len(rate_limiter.client_limits),
                "blocked_clients": sum(
                    1 for client in rate_limiter.client_limits.values()
                    if client.blocked_until and client.blocked_until > datetime.now()
                )
            }
        }
        
        return create_api_response(
            data={
                "database": db_metrics,
                "api": api_metrics
            },
            message="Performance metrics retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Performance metrics retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Performance metrics retrieval failed: {str(e)}"
        )

@app.get("/monitoring/rate-limits", tags=["Monitoring"])
async def get_rate_limit_info(
    client_ip: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get rate limiting information for a client."""
    try:
        client_info = rate_limiter.get_client_info(client_ip)
        
        if client_info:
            return create_api_response(
                data=asdict(client_info),
                message="Rate limit information retrieved successfully"
            )
        else:
            return create_api_response(
                data={"client_ip": client_ip, "status": "no_limits"},
                message="No rate limits found for client"
            )
        
    except Exception as e:
        logger.error(f"Rate limit info retrieval failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rate limit info retrieval failed: {str(e)}"
        )

# Custom OpenAPI schema
def custom_openapi():
    """Customize OpenAPI schema."""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="City Network Monitor API",
        version="2.0.0",
        description="Enterprise-grade API for infrastructure monitoring and analysis",
        routes=app.routes,
    )
    
    # Add security schemes
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    
    # Add security requirements
    openapi_schema["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Application startup event."""
    logger.info("City Network Monitor API starting up...")
    
    # Initialize Sentry if configured
    sentry_dsn = os.getenv("SENTRY_DSN")
    if sentry_dsn:
        sentry_sdk.init(
            dsn=sentry_dsn,
            integrations=[FastApiIntegration(), RedisIntegration()],
            traces_sample_rate=1.0,
        )
        logger.info("Sentry integration initialized")
    
    # Initialize Prometheus metrics
    prometheus_client.REGISTRY.unregister(prometheus_client.GC_COLLECTOR)
    prometheus_client.REGISTRY.unregister(prometheus_client.PLATFORM_COLLECTOR)
    prometheus_client.REGISTRY.unregister(prometheus_client.PROCESS_COLLECTOR)
    
    logger.info("City Network Monitor API startup completed")

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event."""
    logger.info("City Network Monitor API shutting down...")
    
    # Cleanup resources
    try:
        # Cleanup database manager
        db_manager = get_database_manager()
        db_manager.cleanup()
        
        logger.info("Cleanup completed successfully")
        
    except Exception as e:
        logger.error(f"Cleanup failed: {e}")

# Main entry point
if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    ) 