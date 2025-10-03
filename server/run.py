#!/usr/bin/env python3
"""
Startup script for OQL Forge backend
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """Main startup routine"""
    print("🚀 Starting OQL Forge Backend Server")
    
    # Change to server directory
    server_dir = Path(__file__).parent
    os.chdir(server_dir)
    
    # Initialize database
    print("\n📊 Initializing database...")
    try:
        from db_init import initialize_database
        initialize_database("../data")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        print("Please ensure CSV files are in the ../data directory")
        return False
    
    # Check if database has data
    print("\n🔍 Checking database integrity...")
    try:
        from validator import OQLValidator
        validator = OQLValidator()
        if not validator.validate_database_integrity():
            print("❌ Database integrity check failed")
            return False
        print("✅ Database integrity verified")
    except Exception as e:
        print(f"❌ Database check failed: {e}")
        return False
    
    # Start FastAPI server
    print("\n🌐 Starting FastAPI server...")
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "main:app", 
            "--reload", 
            "--host", "0.0.0.0", 
            "--port", "8000"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except Exception as e:
        print(f"❌ Server startup failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()
