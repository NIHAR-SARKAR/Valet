#!/bin/bash
# Install PicoClaw MCP as a systemd service
set -e

SERVICE_NAME="pico-claw-mcp"
SERVICE_FILE="pico-claw-mcp.service"
INSTALL_DIR="/opt/pico-claw-mcp"

echo "=== Installing $SERVICE_NAME systemd service ==="

# Create install directory
sudo mkdir -p "$INSTALL_DIR"
sudo cp -r app scripts requirements.txt Makefile .env "$INSTALL_DIR/" || true

# Install service file
sudo cp "$SERVICE_FILE" /etc/systemd/system/
sudo systemctl daemon-reload

# Enable and start
sudo systemctl enable "$SERVICE_NAME"
echo "Service enabled. Start with: sudo systemctl start $SERVICE_NAME"
echo "Check status:  sudo systemctl status $SERVICE_NAME"
echo "View logs:    sudo journalctl -u $SERVICE_NAME -f"
