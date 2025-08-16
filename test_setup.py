#!/usr/bin/env python3
"""
Test script to verify your Transcript Summarizer setup
Run this before starting the main application to check for common issues
"""

import os
import sys

def check_python_version():
    """Check if Python version is compatible"""
    print("🐍 Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print(f"❌ Python {version.major}.{version.minor} detected. Python 3.7+ required.")
        return False
    else:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} - Compatible!")
        return True

def check_dependencies():
    """Check if required packages are installed"""
    print("\n📦 Checking required packages...")
    
    required_packages = ['flask', 'cohere']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} - Installed")
        except ImportError:
            print(f"❌ {package} - Missing")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n💡 Install missing packages with: pip install {' '.join(missing_packages)}")
        return False
    
    return True

def check_environment_variables():
    """Check if required environment variables are set"""
    print("\n🔑 Checking environment variables...")
    
    required_vars = ['COHERE_API_KEY']
    optional_vars = ['EMAIL_USER', 'EMAIL_PASSWORD', 'SMTP_SERVER', 'SMTP_PORT']
    
    missing_required = []
    missing_optional = []
    
    # Check required variables
    for var in required_vars:
        if os.getenv(var):
            print(f"✅ {var} - Set")
        else:
            print(f"❌ {var} - Missing (Required)")
            missing_required.append(var)
    
    # Check optional variables
    for var in optional_vars:
        if os.getenv(var):
            print(f"✅ {var} - Set")
        else:
            print(f"⚠️  {var} - Missing (Optional)")
            missing_optional.append(var)
    
    if missing_required:
        print(f"\n❌ Missing required environment variables: {', '.join(missing_required)}")
        print("💡 Set these variables before running the application")
        return False
    
    if missing_optional:
        print(f"\n⚠️  Missing optional environment variables: {', '.join(missing_optional)}")
        print("💡 Email functionality will not work without EMAIL_USER and EMAIL_PASSWORD")
    
    return True

def test_cohere_connection():
    """Test Cohere API connection"""
    print("\n🔌 Testing Cohere API connection...")
    
    try:
        import cohere
        api_key = os.getenv('COHERE_API_KEY')
        if not api_key:
            print("❌ COHERE_API_KEY not set")
            return False
        
        co = cohere.Client(api_key)
        
        # Try a simple API call
        response = co.generate(
            model='command',
            prompt='Hello, this is a test.',
            max_tokens=10,
            temperature=0.7
        )
        
        print("✅ Cohere API connection successful!")
        return True
        
    except Exception as e:
        print(f"❌ Cohere API connection failed: {str(e)}")
        print("💡 Check your API key and internet connection")
        return False

def main():
    """Run all checks"""
    print("🚀 Transcript Summarizer Setup Check")
    print("=" * 40)
    
    checks = [
        check_python_version(),
        check_dependencies(),
        check_environment_variables()
    ]
    
    # Only test Cohere if other checks pass
    if all(checks):
        checks.append(test_cohere_connection())
    
    print("\n" + "=" * 40)
    
    if all(checks):
        print("🎉 All checks passed! You're ready to run the application.")
        print("💡 Start the app with: python app.py")
    else:
        print("❌ Some checks failed. Please fix the issues above before running the app.")
        print("\n📚 Check the README.md file for detailed setup instructions.")
    
    return all(checks)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
