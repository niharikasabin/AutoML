#!/bin/bash
# ============================================================
# AutoML Platform - Local Setup Script (macOS/Linux)
# ============================================================

set -e  # Exit on any error

echo "=========================================="
echo "  AutoML Platform - Local Setup"
echo "=========================================="

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Detected Python: $PYTHON_VERSION"

if [[ "$PYTHON_VERSION" != 3.13* ]]; then
    echo "WARNING: You are using Python $PYTHON_VERSION"
    echo "This project is optimized for Python 3.13"
    echo "If you have issues, install Python 3.13 from python.org"
fi

# Step 1: Upgrade pip and build tools
echo ""
echo "[1/6] Upgrading pip, setuptools, and wheel..."
pip install --upgrade pip setuptools wheel

# Step 2: Create virtual environment
echo ""
echo "[2/6] Creating virtual environment..."
cd backend
python3 -m venv venv

# Step 3: Activate virtual environment
echo ""
echo "[3/6] Activating virtual environment..."
source venv/bin/activate

# Step 4: Install dependencies with binary-only preference
echo ""
echo "[4/6] Installing Python dependencies (using pre-built wheels only)..."
pip install --prefer-binary -r requirements.txt

# Step 5: Create environment file
echo ""
echo "[5/6] Setting up environment..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file. You can edit it to customize settings."
fi

# Step 6: Initialize database
echo ""
echo "[6/6] Initializing database..."
python -c "from app.db.session import init_db; init_db()"

echo ""
echo "=========================================="
echo "  Setup Complete!"
echo "=========================================="
echo ""
echo "To start the backend server:"
echo "  cd backend"
echo "  source venv/bin/activate"
echo "  uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "To start the frontend (in a new terminal):"
echo "  cd frontend"
echo "  npm install"
echo "  npm run dev"
echo ""
echo "Then open http://localhost:3000 in your browser."
echo ""
