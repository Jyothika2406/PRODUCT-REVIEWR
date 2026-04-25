#!/usr/bin/env python3
"""
Startup script for the Product Review Analyzer
This script handles setup and launches the Streamlit application
"""

import os
import sys
import subprocess
import importlib.util

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"   Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        'streamlit',
        'transformers',
        'torch',
        'pandas',
        'numpy',
        'scikit-learn',
        'matplotlib',
        'plotly',
        'requests',
        'beautifulsoup4',
        'pymongo',
        'nltk'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        spec = importlib.util.find_spec(package)
        if spec is None:
            missing_packages.append(package)
        else:
            print(f"✅ {package}")
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("   Run: pip install -r requirements.txt")
        return False
    
    return True

def setup_directories():
    """Create necessary directories"""
    directories = ['cache', 'logs']
    
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"📁 Created directory: {directory}")
    
    return True

def check_mongodb():
    """Check MongoDB availability"""
    try:
        from pymongo import MongoClient
        client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
        client.server_info()
        client.close()
        print("✅ MongoDB is available")
        return True
    except Exception:
        print("⚠️  MongoDB not available - will use file-based storage")
        return False

def run_demo():
    """Run the demo script"""
    print("\n🧪 Running component tests...")
    try:
        result = subprocess.run([sys.executable, 'demo.py'], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ All components working correctly")
            return True
        else:
            print("❌ Component tests failed:")
            print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("⚠️  Demo script timed out - continuing anyway")
        return True
    except Exception as e:
        print(f"⚠️  Could not run demo: {e}")
        return True

def launch_streamlit():
    """Launch the Streamlit application"""
    print("\n🚀 Starting Streamlit application...")
    print("   Opening browser at: http://localhost:8501")
    print("   Press Ctrl+C to stop the application")
    
    try:
        # Launch Streamlit
        subprocess.run([sys.executable, '-m', 'streamlit', 'run', 'app.py'])
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except Exception as e:
        print(f"\n❌ Error launching Streamlit: {e}")
        print("   Try running manually: streamlit run app.py")

def main():
    """Main startup function"""
    print("🎯 Product Review Analyzer - Startup Script")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    print("\n📦 Checking dependencies...")
    if not check_dependencies():
        print("\n💡 To install dependencies, run:")
        print("   pip install -r requirements.txt")
        
        # Ask user if they want to install automatically
        try:
            response = input("\nInstall dependencies automatically? (y/n): ").lower()
            if response in ['y', 'yes']:
                print("Installing dependencies...")
                result = subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
                if result.returncode != 0:
                    print("❌ Failed to install dependencies")
                    sys.exit(1)
                print("✅ Dependencies installed successfully")
            else:
                sys.exit(1)
        except KeyboardInterrupt:
            print("\n👋 Installation cancelled")
            sys.exit(1)
    
    # Setup directories
    print("\n📁 Setting up directories...")
    setup_directories()
    
    # Check MongoDB
    print("\n🗄️  Checking database...")
    check_mongodb()
    
    # Run demo (optional)
    print("\n" + "=" * 50)
    try:
        response = input("Run component tests before starting? (y/n): ").lower()
        if response in ['y', 'yes']:
            if not run_demo():
                print("⚠️  Some tests failed, but continuing...")
    except KeyboardInterrupt:
        print("\n👋 Skipping tests")
    
    # Launch application
    print("\n" + "=" * 50)
    launch_streamlit()

if __name__ == "__main__":
    main()