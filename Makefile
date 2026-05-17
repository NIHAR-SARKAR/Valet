# PicoClaw MCP Server Makefile
.PHONY: dev install test clean fmt lint

PYTHON := python3
UV := uv

# Development server (no systemd)
dev:
	$(UV) run --with mcp $(PYTHON) -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Production server via uvicorn directly
run:
	$(PYTHON) -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1

# Install systemd service
install:
	bash scripts/install.sh

# Run tests
test:
	$(PYTHON) -m pytest tests/ -v

# Format code with ruff (if available)
fmt:
	-$(PYTHON) -m ruff format app/ tests/

# Lint with ruff
lint:
	-$(PYTHON) -m ruff check app/ tests/

# Clean generated files
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete
	rm -f app/data/*.jpg app/data/*.png app/data/*.db

# Setup environment
setup:
	bash scripts/setup.sh
