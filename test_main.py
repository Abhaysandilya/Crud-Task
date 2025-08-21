#!/usr/bin/env python3
"""
Simple test script to verify backend setup
"""

import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def test_imports():
    """Test if all required modules can be imported"""
    try:
        from app.core.config import settings
        print("✓ Configuration imported successfully")
        
        from app.core.database import engine, Base
        print("✓ Database configuration imported successfully")
        
        from app.models import User, File, FileContent
        print("✓ Models imported successfully")
        
        from app.schemas import UserCreate, FileUpload
        print("✓ Schemas imported successfully")
        
        from app.core.auth import get_password_hash, verify_password
        print("✓ Authentication utilities imported successfully")
        
        from app.services.file_parser import FileParser
        print("✓ File parser service imported successfully")
        
        print("\n🎉 All imports successful! Backend is ready to run.")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def test_database_connection():
    """Test database connection"""
    try:
        from app.core.database import engine
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            print("✓ Database connection successful")
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing backend setup...\n")
    
    import_success = test_imports()
    print()
    
    if import_success:
        db_success = test_database_connection()
        print()
        
        if db_success:
            print("🚀 Backend is ready! Run with: uvicorn main:app --reload")
        else:
            print("⚠️  Backend setup complete but database connection failed")
    else:
        print("❌ Backend setup incomplete. Please check dependencies.")
        sys.exit(1)
