#!/bin/bash
# Quick start script for O-RAN rApp on Linux/macOS

echo "========================================"
echo "O-RAN rApp - Quick Start"
echo "========================================"
echo ""

# Check Python
echo "Checking Python installation..."
python3 --version
if [ $? -ne 0 ]; then
    echo "ERROR: Python 3 is not installed"
    exit 1
fi

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Copy .env if not exists
if [ ! -f ".env" ]; then
    echo "Creating .env from .env.example..."
    cp .env.example .env
fi

# Run application
echo ""
echo "Starting O-RAN rApp..."
echo "API will be available at: http://localhost:8000"
echo ""

python -m src.main
