#!/bin/bash
# PicoClaw MCP Server — Raspberry Pi Setup Script
set -e

echo "=== PicoClaw MCP Server Setup ==="

# Update system
echo "[1/6] Updating packages..."
sudo apt-get update && sudo apt-get upgrade -y

# Install Python 3.12+ and build tools
echo "[2/6] Installing Python and dependencies..."
sudo apt-get install -y python3 python3-pip python3-venv python3-dev     libcamera-dev libjpeg-dev libtiff-dev libopenjp2-7-dev     libcap-dev libatlas-base-dev

# Install uv (fast Python package manager)
echo "[3/6] Installing uv..."
if ! command -v uv &> /dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Create data directory
echo "[4/6] Creating data directory..."
mkdir -p app/data

# Install Python dependencies with uv
echo "[5/6] Installing Python packages..."
uv pip install --system -r requirements.txt

# Create .env if missing
echo "[6/6] Creating .env if missing..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from example. EDIT THIS FILE before starting."
fi

echo ""
echo "Setup complete! Next steps:"
echo "  1. Edit .env and set API_TOKEN, GOOGLE_CREDENTIALS_PATH, etc."
echo "  2. Run: make dev     (development)"
echo "  3. Or:  make install (systemd service)"
