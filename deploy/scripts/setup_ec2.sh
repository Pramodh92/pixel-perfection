#!/bin/bash

# EC2 Instance Setup Script
# This script should be run on a fresh Ubuntu 22.04 instance

set -e

echo "Setting up EC2 instance for Pixel Perfection..."

# Update system
echo "Updating system packages..."
sudo apt-get update
sudo apt-get upgrade -y

# Install Python 3.11
echo "Installing Python 3.11..."
sudo apt-get install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev python3-pip

# Install system dependencies
echo "Installing system dependencies..."
sudo apt-get install -y \
    git \
    nginx \
    supervisor \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-opencv \
    libopencv-dev

# Install AWS CLI
echo "Installing AWS CLI..."
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install
rm -rf aws awscliv2.zip

# Create application directory
echo "Creating application directory..."
sudo mkdir -p /var/www/pixel-perfection
sudo chown -R ubuntu:ubuntu /var/www/pixel-perfection

# Create Python virtual environment
echo "Creating Python virtual environment..."
cd /var/www/pixel-perfection
python3.11 -m venv venv

# Configure firewall
echo "Configuring firewall..."
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

echo "✅ EC2 instance setup complete!"
echo ""
echo "Next steps:"
echo "1. Clone your repository to /var/www/pixel-perfection"
echo "2. Install Python dependencies: source venv/bin/activate && pip install -r requirements.txt"
echo "3. Configure environment variables in /var/www/pixel-perfection/.env"
echo "4. Set up Nginx configuration"
echo "5. Set up systemd service"
