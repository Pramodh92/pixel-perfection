#!/bin/bash

# Application Deployment Script
# Run this on EC2 instance to deploy/update the application

set -e

APP_DIR="/var/www/pixel-perfection"
REPO_URL="https://github.com/yourusername/pixel-perfection.git"  # Update this

echo "Deploying Pixel Perfection application..."

# Navigate to app directory
cd "$APP_DIR"

# Pull latest code
if [ -d ".git" ]; then
    echo "Updating existing repository..."
    git pull origin main
else
    echo "Cloning repository..."
    git clone "$REPO_URL" .
fi

# Activate virtual environment
source venv/bin/activate

# Install/update dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run database migrations if needed
# echo "Running migrations..."
# python migrate.py

# Collect static files (if applicable)
# echo "Collecting static files..."
# python manage.py collectstatic --noinput

# Restart services
echo "Restarting services..."
sudo systemctl restart pixel-perfection
sudo systemctl restart nginx

# Check service status
echo "Checking service status..."
sudo systemctl status pixel-perfection --no-pager

echo "✅ Deployment complete!"
echo ""
echo "Application logs: sudo journalctl -u pixel-perfection -f"
echo "Nginx logs: sudo tail -f /var/log/nginx/error.log"
