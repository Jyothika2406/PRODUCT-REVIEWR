#!/usr/bin/env python3
"""
Startup script to run both Streamlit and Flask servers
"""

import subprocess
import sys
import os
import time
import threading
import webbrowser
from pathlib import Path

def run_flask_server():
    """Run the Flask backend server"""
    print("🚀 Starting Flask Backend Server on http://localhost:5000")
    
    # Change to backend directory
    backend_dir = Path(__file__).parent / "backend"
    
    try:
        subprocess.run([
            sys.executable, "app.py"
        ], cwd=backend_dir, check=True)
    except KeyboardInterrupt:
        print("\n🛑 Flask server stopped")
    except Exception as e:
        print(f"❌ Flask server error: {e}")

def run_streamlit_server():
    """Run the Streamlit frontend server"""
    print("🚀 Starting Streamlit Frontend Server on http://localhost:8501")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py", 
            "--server.port=8501",
            "--server.address=localhost"
        ], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Streamlit server stopped")
    except Exception as e:
        print(f"❌ Streamlit server error: {e}")

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = ['flask', 'streamlit', 'transformers', 'pymongo']
    missing = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing packages: {', '.join(missing)}")
        print("📦 Installing dependencies...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        return True
    
    print("✅ All dependencies are installed")
    return True

def open_browsers():
    """Open browsers after a delay"""
    time.sleep(3)  # Wait for servers to start
    
    print("\n🌐 Opening browsers...")
    try:
        webbrowser.open("http://localhost:5000")  # Flask app
        time.sleep(1)
        webbrowser.open("http://localhost:8501")  # Streamlit app
    except Exception as e:
        print(f"⚠️ Could not open browsers automatically: {e}")
        print("📱 Manual URLs:")
        print("   Flask Backend:    http://localhost:5000")
        print("   Streamlit Frontend: http://localhost:8501")

def main():
    """Main function to start both servers"""
    print("🎯 Product Review Analyzer - Multi-Server Startup")
    print("=" * 60)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    print("\n🔧 Starting servers...")
    print("   Flask Backend:     http://localhost:5000")
    print("   Streamlit Frontend: http://localhost:8501")
    print("\n💡 Choose your preferred interface:")
    print("   • Flask: Modern web interface with charts")
    print("   • Streamlit: Interactive data science interface")
    print("\n⚠️  Press Ctrl+C to stop all servers")
    print("=" * 60)
    
    try:
        # Start browser opener in background
        browser_thread = threading.Thread(target=open_browsers, daemon=True)
        browser_thread.start()
        
        # Start Flask server in background thread
        flask_thread = threading.Thread(target=run_flask_server, daemon=True)
        flask_thread.start()
        
        # Give Flask a moment to start
        time.sleep(2)
        
        # Start Streamlit server in main thread (this will block)
        run_streamlit_server()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down all servers...")
        print("👋 Thank you for using Product Review Analyzer!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()