# City Network Monitor (CNM) - Enterprise Edition
# Comprehensive Makefile for development, testing, and deployment

.PHONY: help install setup dev test prod clean docker-build docker-up docker-down docker-logs docker-shell docker-clean
.PHONY: lint format type-check security-check test-all test-coverage test-performance test-integration
.PHONY: backup restore migrate rollback deploy-monitoring deploy-production deploy-staging
.PHONY: logs health metrics performance-analysis system-status

# Default target
.DEFAULT_GOAL := help

# Variables
APP_NAME := cnm
APP_VERSION := 2.0.0
PYTHON := python3
PIP := pip3
DOCKER_COMPOSE := docker-compose
DOCKER := docker
PYTEST := pytest
BLACK := black
FLAKE8 := flake8
MYPY := mypy
BANDIT := bandit
SAFETY := safety

# Colors for output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
BLUE := \033[0;34m
PURPLE := \033[0;35m
CYAN := \033[0;36m
NC := \033[0m # No Color

# Help target
help: ## Show this help message
	@echo "$(CYAN)City Network Monitor (CNM) - Enterprise Edition$(NC)"
	@echo "$(CYAN)================================================$(NC)"
	@echo ""
	@echo "$(YELLOW)Available commands:$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)Environment profiles:$(NC)"
	@echo "  $(GREEN)dev$(NC)      - Development environment"
	@echo "  $(GREEN)test$(NC)     - Testing environment"
	@echo "  $(GREEN)prod$(NC)     - Production environment"
	@echo "  $(GREEN)monitoring$(NC) - Monitoring stack (Prometheus, Grafana, etc.)"
	@echo ""
	@echo "$(YELLOW)Examples:$(NC)"
	@echo "  make dev              # Start development environment"
	@echo "  make test             # Run all tests"
	@echo "  make prod             # Start production environment"
	@echo "  make deploy-monitoring # Deploy monitoring stack"

# Installation and Setup
install: ## Install Python dependencies
	@echo "$(BLUE)Installing Python dependencies...$(NC)"
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements.txt
	@echo "$(GREEN)Dependencies installed successfully!$(NC)"

install-dev: ## Install development dependencies
	@echo "$(BLUE)Installing development dependencies...$(NC)"
	$(PIP) install --upgrade pip setuptools wheel
	$(PIP) install -r requirements.txt
	$(PIP) install -r requirements-dev.txt
	@echo "$(GREEN)Development dependencies installed successfully!$(NC)"

setup: ## Initial setup of the project
	@echo "$(BLUE)Setting up City Network Monitor...$(NC)"
	@mkdir -p logs data cache uploads exports backups models
	@cp .env.example .env 2>/dev/null || echo "$(YELLOW)Warning: .env.example not found$(NC)"
	@echo "$(GREEN)Project setup completed!$(NC)"
	@echo "$(YELLOW)Please configure your .env file before starting the application$(NC)"

# Development
dev: ## Start development environment
	@echo "$(BLUE)Starting development environment...$(NC)"
	$(DOCKER_COMPOSE) --profile dev up -d
	@echo "$(GREEN)Development environment started!$(NC)"
	@echo "$(CYAN)Application: http://localhost:8002$(NC)"
	@echo "$(CYAN)API Docs: http://localhost:8002/docs$(NC)"

dev-logs: ## Show development logs
	$(DOCKER_COMPOSE) --profile dev logs -f

dev-shell: ## Open shell in development container
	$(DOCKER_COMPOSE) --profile dev exec cnm-dev /bin/bash

# Testing
test: ## Run all tests
	@echo "$(BLUE)Running tests...$(NC)"
	$(PYTEST) tests/ -v --cov=. --cov-report=term-missing

test-coverage: ## Run tests with coverage report
	@echo "$(BLUE)Running tests with coverage...$(NC)"
	$(PYTEST) tests/ -v --cov=. --cov-report=html --cov-report=term-missing
	@echo "$(GREEN)Coverage report generated in htmlcov/$(NC)"

test-performance: ## Run performance tests
	@echo "$(BLUE)Running performance tests...$(NC)"
	$(PYTEST) tests/test_performance/ -v -m performance

test-integration: ## Run integration tests
	@echo "$(BLUE)Running integration tests...$(NC)"
	$(PYTEST) tests/test_integration/ -v -m integration

test-docker: ## Run tests in Docker
	@echo "$(BLUE)Running tests in Docker...$(NC)"
	$(DOCKER_COMPOSE) --profile test up --abort-on-container-exit

# Code Quality
lint: ## Run linter
	@echo "$(BLUE)Running linter...$(NC)"
	$(FLAKE8) . --count --select=E9,F63,F7,F82 --show-source --statistics
	$(FLAKE8) . --count --exit-zero --max-complexity=10 --max-line-length=88 --statistics

format: ## Format code with Black
	@echo "$(BLUE)Formatting code...$(NC)"
	$(BLACK) . --line-length=88

format-check: ## Check code formatting
	@echo "$(BLUE)Checking code formatting...$(NC)"
	$(BLACK) . --check --line-length=88

type-check: ## Run type checker
	@echo "$(BLUE)Running type checker...$(NC)"
	$(MYPY) .

security-check: ## Run security checks
	@echo "$(BLUE)Running security checks...$(NC)"
	$(BANDIT) -r . -f json -o bandit-report.json || true
	$(SAFETY) check --json --output safety-report.json || true
	@echo "$(GREEN)Security reports generated: bandit-report.json, safety-report.json$(NC)"

quality: format lint type-check security-check ## Run all quality checks

# Docker Operations
docker-build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(NC)"
	$(DOCKER_COMPOSE) build --no-cache

docker-up: ## Start all Docker services
	@echo "$(BLUE)Starting Docker services...$(NC)"
	$(DOCKER_COMPOSE) up -d

docker-down: ## Stop all Docker services
	@echo "$(BLUE)Stopping Docker services...$(NC)"
	$(DOCKER_COMPOSE) down

docker-logs: ## Show Docker logs
	$(DOCKER_COMPOSE) logs -f

docker-shell: ## Open shell in main container
	$(DOCKER_COMPOSE) exec cnm /bin/bash

docker-clean: ## Clean Docker resources
	@echo "$(BLUE)Cleaning Docker resources...$(NC)"
	$(DOCKER_COMPOSE) down -v --remove-orphans
	$(DOCKER) system prune -f
	$(DOCKER) volume prune -f

# Production
prod: ## Start production environment
	@echo "$(BLUE)Starting production environment...$(NC)"
	$(DOCKER_COMPOSE) --profile production up -d
	@echo "$(GREEN)Production environment started!$(NC)"
	@echo "$(CYAN)Application: http://localhost:8000$(NC)"
	@echo "$(CYAN)API Docs: http://localhost:8000/docs$(NC)"

prod-logs: ## Show production logs
	$(DOCKER_COMPOSE) --profile production logs -f

prod-shell: ## Open shell in production container
	$(DOCKER_COMPOSE) --profile production exec cnm /bin/bash

# Monitoring
deploy-monitoring: ## Deploy monitoring stack
	@echo "$(BLUE)Deploying monitoring stack...$(NC)"
	$(DOCKER_COMPOSE) --profile monitoring up -d
	@echo "$(GREEN)Monitoring stack deployed!$(NC)"
	@echo "$(CYAN)Prometheus: http://localhost:9090$(NC)"
	@echo "$(CYAN)Grafana: http://localhost:3000 (admin/admin)$(NC)"
	@echo "$(CYAN)Kibana: http://localhost:5601$(NC)"
	@echo "$(CYAN)Elasticsearch: http://localhost:9200$(NC)"

monitoring-logs: ## Show monitoring logs
	$(DOCKER_COMPOSE) --profile monitoring logs -f

# Database Operations
migrate: ## Run database migrations
	@echo "$(BLUE)Running database migrations...$(NC)"
	$(DOCKER_COMPOSE) exec cnm alembic upgrade head

migrate-dev: ## Run database migrations in development
	@echo "$(BLUE)Running database migrations in development...$(NC)"
	$(DOCKER_COMPOSE) --profile dev exec cnm-dev alembic upgrade head

rollback: ## Rollback database migrations
	@echo "$(BLUE)Rolling back database migrations...$(NC)"
	$(DOCKER_COMPOSE) exec cnm alembic downgrade -1

migrate-status: ## Show migration status
	@echo "$(BLUE)Migration status:$(NC)"
	$(DOCKER_COMPOSE) exec cnm alembic current

# Backup and Restore
backup: ## Create database backup
	@echo "$(BLUE)Creating database backup...$(NC)"
	$(DOCKER_COMPOSE) --profile backup up --abort-on-container-exit
	@echo "$(GREEN)Backup completed!$(NC)"

restore: ## Restore database from backup
	@echo "$(RED)WARNING: This will overwrite the current database!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		echo "$(BLUE)Restoring database...$(NC)"; \
		$(DOCKER_COMPOSE) exec postgres pg_restore -U cnm -d cnm_db /backups/latest.dump; \
		echo "$(GREEN)Restore completed!$(NC)"; \
	else \
		echo "$(YELLOW)Restore cancelled$(NC)"; \
	fi

# System Operations
logs: ## Show application logs
	@echo "$(BLUE)Application logs:$(NC)"
	tail -f logs/cnm_$(shell date +%Y-%m-%d).log

health: ## Check system health
	@echo "$(BLUE)System health check:$(NC)"
	curl -s http://localhost:8000/health | jq . || echo "$(RED)Health check failed$(NC)"

metrics: ## Show system metrics
	@echo "$(BLUE)System metrics:$(NC)"
	curl -s http://localhost:8000/metrics | head -20 || echo "$(RED)Metrics endpoint not available$(NC)"

performance-analysis: ## Analyze system performance
	@echo "$(BLUE)Performance analysis:$(NC)"
	@echo "$(CYAN)CPU Usage:$(NC)"
	$(DOCKER_COMPOSE) exec cnm ps aux | grep python | head -5
	@echo "$(CYAN)Memory Usage:$(NC)"
	$(DOCKER_COMPOSE) exec cnm free -h
	@echo "$(CYAN)Disk Usage:$(NC)"
	$(DOCKER_COMPOSE) exec cnm df -h

system-status: ## Show comprehensive system status
	@echo "$(BLUE)System Status Report$(NC)"
	@echo "$(CYAN)===================$(NC)"
	@echo "$(CYAN)Container Status:$(NC)"
	$(DOCKER_COMPOSE) ps
	@echo ""
	@echo "$(CYAN)Resource Usage:$(NC)"
	$(DOCKER) stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}"
	@echo ""
	@echo "$(CYAN)Database Connections:$(NC)"
	$(DOCKER_COMPOSE) exec postgres psql -U cnm -d cnm_db -c "SELECT count(*) as active_connections FROM pg_stat_activity WHERE state = 'active';" 2>/dev/null || echo "$(RED)Database not accessible$(NC)"

# CI/CD
ci: ## Run CI checks
	@echo "$(BLUE)Running CI checks...$(NC)"
	$(DOCKER_COMPOSE) --profile ci up --abort-on-container-exit

ci-logs: ## Show CI logs
	$(DOCKER_COMPOSE) --profile ci logs

# Maintenance
clean: ## Clean project files
	@echo "$(BLUE)Cleaning project files...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete
	find . -type f -name "*.log" -delete
	@echo "$(GREEN)Cleanup completed!$(NC)"

clean-docker: ## Clean Docker resources
	@echo "$(BLUE)Cleaning Docker resources...$(NC)"
	$(DOCKER_COMPOSE) down -v --remove-orphans
	$(DOCKER) system prune -af
	$(DOCKER) volume prune -f
	$(DOCKER) image prune -af
	@echo "$(GREEN)Docker cleanup completed!$(NC)"

# Utility Commands
env-check: ## Check environment variables
	@echo "$(BLUE)Environment check:$(NC)"
	@echo "$(CYAN)Required variables:$(NC)"
	@test -n "$$DATABASE_URL" && echo "$(GREEN)✓ DATABASE_URL$(NC)" || echo "$(RED)✗ DATABASE_URL$(NC)"
	@test -n "$$REDIS_URL" && echo "$(GREEN)✓ REDIS_URL$(NC)" || echo "$(RED)✗ REDIS_URL$(NC)"
	@test -n "$$SECRET_KEY" && echo "$(GREEN)✓ SECRET_KEY$(NC)" || echo "$(RED)✗ SECRET_KEY$(NC)"
	@test -n "$$JWT_SECRET" && echo "$(GREEN)✓ JWT_SECRET$(NC)" || echo "$(RED)✗ JWT_SECRET$(NC)"

version: ## Show version information
	@echo "$(CYAN)City Network Monitor $(APP_VERSION)$(NC)"
	@echo "$(CYAN)Python: $(shell $(PYTHON) --version)$(NC)"
	@echo "$(CYAN)Docker: $(shell $(DOCKER) --version)$(NC)"
	@echo "$(CYAN)Docker Compose: $(shell $(DOCKER_COMPOSE) --version)$(NC)"

# Development Workflow
dev-workflow: setup install-dev dev ## Complete development setup
	@echo "$(GREEN)Development environment ready!$(NC)"

test-workflow: test-coverage lint type-check ## Complete testing workflow
	@echo "$(GREEN)Testing workflow completed!$(NC)"

deploy-workflow: docker-build prod deploy-monitoring ## Complete deployment workflow
	@echo "$(GREEN)Deployment workflow completed!$(NC)"

# Quick Commands
up: docker-up ## Quick start (alias for docker-up)
down: docker-down ## Quick stop (alias for docker-down)
restart: docker-down docker-up ## Restart all services
status: system-status ## Quick status (alias for system-status)

# Documentation
docs: ## Generate documentation
	@echo "$(BLUE)Generating documentation...$(NC)"
	@mkdir -p docs
	@echo "# City Network Monitor Documentation" > docs/README.md
	@echo "Generated on $(shell date)" >> docs/README.md
	@echo "$(GREEN)Documentation generated in docs/$(NC)"

# Performance Testing
benchmark: ## Run performance benchmarks
	@echo "$(BLUE)Running performance benchmarks...$(NC)"
	$(PYTHON) -m pytest tests/test_performance/ -v --benchmark-only

load-test: ## Run load tests
	@echo "$(BLUE)Running load tests...$(NC)"
	$(PYTHON) -m locust -f tests/load/locustfile.py --host=http://localhost:8000

# Security
security-audit: ## Run comprehensive security audit
	@echo "$(BLUE)Running security audit...$(NC)"
	$(BANDIT) -r . -f json -o security-audit.json
	$(SAFETY) check --json --output dependency-audit.json
	$(DOCKER) run --rm -v $(PWD):/app aquasec/trivy fs /app
	@echo "$(GREEN)Security audit completed!$(NC)"

# Monitoring and Alerting
monitor: ## Start monitoring dashboard
	@echo "$(BLUE)Starting monitoring dashboard...$(NC)"
	$(DOCKER_COMPOSE) --profile monitoring up -d
	@echo "$(GREEN)Monitoring dashboard started!$(NC)"
	@echo "$(CYAN)Grafana: http://localhost:3000 (admin/admin)$(NC)"
	@echo "$(CYAN)Prometheus: http://localhost:9090$(NC)"

# Development Tools
jupyter: ## Start Jupyter notebook
	@echo "$(BLUE)Starting Jupyter notebook...$(NC)"
	$(PYTHON) -m jupyter notebook --ip=0.0.0.0 --port=8888 --no-browser --allow-root

ipython: ## Start IPython shell
	@echo "$(BLUE)Starting IPython shell...$(NC)"
	$(PYTHON) -m IPython

# Database Management
db-shell: ## Open database shell
	@echo "$(BLUE)Opening database shell...$(NC)"
	$(DOCKER_COMPOSE) exec postgres psql -U cnm -d cnm_db

db-backup: ## Create database backup
	@echo "$(BLUE)Creating database backup...$(NC)"
	$(DOCKER_COMPOSE) exec postgres pg_dump -U cnm cnm_db > backups/cnm_backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)Backup created in backups/$(NC)"

# Log Analysis
log-analysis: ## Analyze application logs
	@echo "$(BLUE)Analyzing application logs...$(NC)"
	@echo "$(CYAN)Error count:$(NC)"
	grep -c "ERROR" logs/cnm_$(shell date +%Y-%m-%d).log 2>/dev/null || echo "0"
	@echo "$(CYAN)Warning count:$(NC)"
	grep -c "WARNING" logs/cnm_$(shell date +%Y-%m-%d).log 2>/dev/null || echo "0"
	@echo "$(CYAN)Recent errors:$(NC)"
	tail -n 50 logs/cnm_$(shell date +%Y-%m-%d).log | grep "ERROR" | tail -n 5 || echo "No recent errors"

# System Maintenance
maintenance: ## Run system maintenance tasks
	@echo "$(BLUE)Running system maintenance...$(NC)"
	@echo "$(CYAN)Cleaning old logs...$(NC)"
	find logs/ -name "*.log" -mtime +30 -delete 2>/dev/null || true
	@echo "$(CYAN)Cleaning old backups...$(NC)"
	find backups/ -name "*.sql" -mtime +90 -delete 2>/dev/null || true
	@echo "$(CYAN)Cleaning cache...$(NC)"
	rm -rf cache/* 2>/dev/null || true
	@echo "$(GREEN)Maintenance completed!$(NC)"

# Emergency Commands
emergency-stop: ## Emergency stop all services
	@echo "$(RED)EMERGENCY STOP - Stopping all services...$(NC)"
	$(DOCKER_COMPOSE) down --remove-orphans
	$(DOCKER) stop $$($(DOCKER) ps -q) 2>/dev/null || true
	@echo "$(GREEN)All services stopped!$(NC)"

emergency-restart: ## Emergency restart all services
	@echo "$(RED)EMERGENCY RESTART - Restarting all services...$(NC)"
	$(DOCKER_COMPOSE) down --remove-orphans
	$(DOCKER_COMPOSE) up -d
	@echo "$(GREEN)All services restarted!$(NC)"

# Help for specific profiles
help-dev: ## Show development profile help
	@echo "$(CYAN)Development Profile Commands:$(NC)"
	@echo "  make dev              - Start development environment"
	@echo "  make dev-logs         - Show development logs"
	@echo "  make dev-shell        - Open development shell"
	@echo "  make test-docker      - Run tests in Docker"

help-prod: ## Show production profile help
	@echo "$(CYAN)Production Profile Commands:$(NC)"
	@echo "  make prod             - Start production environment"
	@echo "  make prod-logs        - Show production logs"
	@echo "  make prod-shell       - Open production shell"
	@echo "  make deploy-monitoring - Deploy monitoring stack"

help-monitoring: ## Show monitoring profile help
	@echo "$(CYAN)Monitoring Profile Commands:$(NC)"
	@echo "  make deploy-monitoring - Deploy monitoring stack"
	@echo "  make monitoring-logs   - Show monitoring logs"
	@echo "  make monitor           - Start monitoring dashboard"
	@echo "  make health            - Check system health"
	@echo "  make metrics           - Show system metrics"
