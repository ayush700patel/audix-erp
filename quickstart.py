#!/usr/bin/env python
"""
AUDIX ERP - Quick Setup Script
Initializes database and seeds data for the first time
"""

import os
import sys
import subprocess

def print_header(text):
    print("\n" + "="*60)
    print(f"  ✨ {text}")
    print("="*60 + "\n")

def print_step(number, text):
    print(f"  {number}. {text}")

def print_success(text):
    print(f"  ✅ {text}\n")

def print_error(text):
    print(f"  ❌ {text}\n")
    sys.exit(1)

def main():
    print_header("AUDIX ERP - First Time Setup")
    
    # Step 1: Check Python version
    print_step(1, "Checking Python version...")
    if sys.version_info < (3, 9):
        print_error(f"Python 3.9+ required! You have {sys.version}")
    print_success(f"Python {sys.version.split()[0]} ✓")
    
    # Step 2: Navigate to backend directory
    print_step(2, "Navigating to backend directory...")
    backend_path = os.path.join(os.getcwd(), "backend")
    if not os.path.exists(backend_path):
        print_error("backend/ directory not found!")
    os.chdir(backend_path)
    print_success(f"Changed to {backend_path}")
    
    # Step 3: Check if database exists
    print_step(3, "Checking database...")
    db_path = os.path.join(backend_path, "audix.db")
    if os.path.exists(db_path):
        response = input("  Database already exists. Reinitialize? (y/n): ")
        if response.lower() != 'y':
            print("  Skipping database initialization...")
        else:
            os.remove(db_path)
            print_success("Deleted existing database")
    else:
        print("  Database not found - will be created")
    
    # Step 4: Run seed script
    print_step(4, "Seeding database with demo data...")
    try:
        from enhanced_seed import EnhancedSeed
        from database import SessionLocal, Base, engine
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        
        # Run seed functions
        EnhancedSeed.run_all(db)
        
        print_success("Database seeded successfully!")
    except Exception as e:
        print_error(f"Error seeding database: {str(e)}")
    
    # Step 5: Show startup instructions
    print_header("Setup Complete! 🎉")
    
    print("Next steps:")
    print_step(1, "Start the backend server:")
    print("  python backend/main.py")
    print()
    print_step(2, "In another terminal, serve the frontend:")
    print("  cd frontend")
    print("  python -m http.server 3000")
    print()
    print_step(3, "Open browser to:")
    print("  http://localhost:3000")
    print()
    print_step(4, "Login with:")
    print("  Email: finance.officer@institution.edu")
    print("  Password: password123")
    print()
    
    print_header("Documentation Files")
    print("  📖 IMPLEMENTATION_GUIDE.md - Complete setup & features")
    print("  🎨 FRONTEND_ENHANCEMENT_GUIDE.md - UI improvements")
    print("  🔄 REBRANDING_GUIDE.md - Customize for your institution")
    print("  📝 ENHANCEMENT_SUMMARY.md - What's new")
    print()
    
    print_header("Test These Commands")
    print("  1. 'Add 500 to due amount for unpaid students'")
    print("  2. 'Show vendors in IT Equipment category'")
    print("  3. 'Generate GST report in Excel format'")
    print("  4. 'Forecast spending for next 3 months'")
    print("  5. 'Mark fee paid for STU24CS0001'")
    print()
    
    print_success("All set! Happy coding! 🚀")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
