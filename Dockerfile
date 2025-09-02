# Multi-stage Dockerfile for City Network Monitor (CNM) - Enterprise Edition
# Build stage for optimized production image

# Stage 1: Base image with system dependencies
FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    # System utilities
    curl \
    wget \
    gnupg \
    lsb-release \
    ca-certificates \
    # Build dependencies
    build-essential \
    gcc \
    g++ \
    make \
    cmake \
    pkg-config \
    # Image processing dependencies
    libopencv-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    # Database dependencies
    libpq-dev \
    libmysqlclient-dev \
    libsqlite3-dev \
    # Geospatial dependencies
    libgeos-dev \
    libproj-dev \
    libgdal-dev \
    # Network dependencies
    libssl-dev \
    libffi-dev \
    # Compression dependencies
    liblz4-dev \
    libzstd-dev \
    # Monitoring dependencies
    procps \
    htop \
    iotop \
    # Security dependencies
    apparmor \
    apparmor-utils \
    # Cleanup
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Stage 2: Python dependencies
FROM base as python-deps

# Create non-root user for security
RUN groupadd -r cnm && useradd -r -g cnm cnm

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# Stage 3: Application build
FROM base as app

# Create non-root user for security
RUN groupadd -r cnm && useradd -r -g cnm cnm

# Set working directory
WORKDIR /app

# Copy Python dependencies from previous stage
COPY --from=python-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=python-deps /usr/local/bin /usr/local/bin

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/cache /app/uploads /app/exports && \
    chown -R cnm:cnm /app

# Stage 4: Production image
FROM app as production

# Security hardening
RUN # Remove unnecessary packages
    apt-get update && apt-get remove -y \
        build-essential \
        gcc \
        g++ \
        make \
        cmake \
        pkg-config \
        libopencv-dev \
        libgl1-mesa-glx \
        libglib2.0-0 \
        libsm6 \
        libxext6 \
        libxrender-dev \
        libgomp1 \
        libpq-dev \
        libmysqlclient-dev \
        libsqlite3-dev \
        libgeos-dev \
        libproj-dev \
        libgdal-dev \
        libssl-dev \
        libffi-dev \
        liblz4-dev \
        libzstd-dev \
        procps \
        htop \
        iotop \
        apparmor \
        apparmor-utils \
    && apt-get autoremove -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install only runtime dependencies
RUN apt-get update && apt-get install -y \
    # Runtime dependencies
    libopencv-core4.8 \
    libopencv-imgproc4.8 \
    libopencv-imgcodecs4.8 \
    libopencv-video4.8 \
    libopencv-highgui4.8 \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    libpq5 \
    libmysqlclient21 \
    libsqlite3-0 \
    libgeos-c1v5 \
    libproj22 \
    libgdal30 \
    libssl3 \
    libffi8 \
    liblz4-1 \
    libzstd1 \
    # Security packages
    apparmor \
    apparmor-utils \
    # Cleanup
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Switch to non-root user
USER cnm

# Set environment variables
ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Create entrypoint script
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
# Wait for database\n\
echo "Waiting for database..."\n\
while ! nc -z $DB_HOST $DB_PORT; do\n\
  sleep 1\n\
done\n\
echo "Database is ready!"\n\
\n\
# Wait for Redis\n\
echo "Waiting for Redis..."\n\
while ! nc -z $REDIS_HOST $REDIS_PORT; do\n\
  sleep 1\n\
done\n\
echo "Redis is ready!"\n\
\n\
# Run database migrations\n\
echo "Running database migrations..."\n\
alembic upgrade head || echo "Migrations failed, continuing..."\n\
\n\
# Start application\n\
echo "Starting City Network Monitor..."\n\
exec uvicorn api.app:app --host 0.0.0.0 --port 8000 --workers 4\n\
' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

# Set entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]

# Default command
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# Labels for metadata
LABEL maintainer="CNM Team <team@citynetworkmonitor.com>" \
      version="2.0.0" \
      description="Enterprise-grade City Network Monitor system" \
      org.opencontainers.image.title="City Network Monitor" \
      org.opencontainers.image.description="AI-powered infrastructure monitoring for smart cities" \
      org.opencontainers.image.version="2.0.0" \
      org.opencontainers.image.vendor="City Network Monitor" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.source="https://github.com/your-org/city-network-monitor"

# Stage 5: Development image
FROM app as development

# Install development dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    pytest-cov \
    pytest-mock \
    black \
    flake8 \
    mypy \
    pre-commit \
    ipython \
    jupyter

# Install additional development tools
RUN apt-get update && apt-get install -y \
    vim \
    nano \
    git \
    htop \
    iotop \
    procps \
    net-tools \
    iputils-ping \
    telnet \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Development entrypoint
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
# Install pre-commit hooks\n\
pre-commit install || echo "Pre-commit not available"\n\
\n\
# Start development server\n\
echo "Starting City Network Monitor in development mode..."\n\
exec uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload\n\
' > /app/dev-entrypoint.sh && chmod +x /app/dev-entrypoint.sh

# Development command
CMD ["/app/dev-entrypoint.sh"]

# Stage 6: Testing image
FROM app as testing

# Install testing dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    pytest-cov \
    pytest-mock \
    pytest-xdist \
    pytest-html \
    pytest-json-report \
    coverage \
    factory-boy \
    faker \
    responses \
    freezegun \
    httpx

# Copy test configuration
COPY pytest.ini .
COPY tests/ tests/

# Test entrypoint
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
echo "Running tests..."\n\
pytest tests/ -v --cov=. --cov-report=html --cov-report=term-missing\n\
\n\
echo "Tests completed!"\n\
' > /app/test-entrypoint.sh && chmod +x /app/test-entrypoint.sh

# Test command
CMD ["/app/test-entrypoint.sh"]

# Stage 7: CI/CD image
FROM app as ci

# Install CI/CD dependencies
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    pytest-cov \
    pytest-mock \
    pytest-xdist \
    pytest-html \
    pytest-json-report \
    coverage \
    factory-boy \
    faker \
    responses \
    freezegun \
    httpx \
    black \
    flake8 \
    mypy \
    safety \
    bandit

# Install CI tools
RUN apt-get update && apt-get install -y \
    git \
    curl \
    jq \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# CI entrypoint
RUN echo '#!/bin/bash\n\
set -e\n\
\n\
echo "Running CI checks..."\n\
\n\
# Code formatting check\n\
echo "Checking code formatting..."\n\
black --check . || (echo "Code formatting check failed. Run: black ." && exit 1)\n\
\n\
# Linting check\n\
echo "Running linter..."\n\
flake8 . || exit 1\n\
\n\
# Type checking\n\
echo "Running type checker..."\n\
mypy . || exit 1\n\
\n\
# Security check\n\
echo "Running security checks..."\n\
bandit -r . || exit 1\n\
\n\
# Dependency security check\n\
echo "Checking dependencies..."\n\
safety check || exit 1\n\
\n\
# Tests\n\
echo "Running tests..."\n\
pytest tests/ -v --cov=. --cov-report=xml --cov-report=term-missing --junitxml=test-results.xml\n\
\n\
echo "CI checks completed successfully!"\n\
' > /app/ci-entrypoint.sh && chmod +x /app/ci-entrypoint.sh

# CI command
CMD ["/app/ci-entrypoint.sh"]
