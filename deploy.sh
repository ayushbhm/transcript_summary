#!/bin/bash

# Transcript Summarizer Production Deployment Script
# Run this script to set up your production environment

echo "🚀 Transcript Summarizer Production Deployment"
echo "=============================================="

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found!"
    echo "💡 Please create .env file from env_template.txt first:"
    echo "   cp env_template.txt .env"
    echo "   nano .env"
    exit 1
fi

echo "✅ .env file found"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

echo "✅ Virtual environment ready"

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install production requirements
echo "📥 Installing production requirements..."
pip install -r requirements_production.txt

# Generate secure secret key
echo "🔐 Generating secure secret key..."
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
echo "Generated secret key: $SECRET_KEY"
echo "💡 Add this to your .env file as FLASK_SECRET_KEY"

# Security check
echo "🔍 Running security checks..."
if command -v bandit &> /dev/null; then
    bandit -r . -f txt -o security_report.txt
    echo "✅ Security scan completed (see security_report.txt)"
else
    echo "⚠️  Bandit not installed. Install with: pip install bandit"
fi

# Check environment variables
echo "🔍 Checking environment variables..."
python3 -c "
import os
from dotenv import load_dotenv
load_dotenv()

required_vars = ['COHERE_API_KEY', 'EMAIL_USER', 'EMAIL_PASSWORD', 'FLASK_SECRET_KEY']
missing_vars = [var for var in required_vars if not os.getenv(var)]

if missing_vars:
    print(f'❌ Missing required environment variables: {missing_vars}')
    exit(1)
else:
    print('✅ All required environment variables are set')
"

# Test the application
echo "🧪 Testing application..."
python3 test_setup.py

echo ""
echo "🎉 Deployment preparation completed!"
echo ""
echo "📋 Next steps:"
echo "1. Update your .env file with the generated secret key"
echo "2. Test the application: python3 app.py"
echo "3. For production, use: gunicorn -w 4 -b 127.0.0.1:5000 app:app"
echo "4. Set up reverse proxy (Nginx/Apache) with HTTPS"
echo ""
echo "📚 See DEPLOYMENT_SECURITY_GUIDE.md for detailed instructions"
echo "🔒 Security is configured and ready for production!"
