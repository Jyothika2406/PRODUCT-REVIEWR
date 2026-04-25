"""Quick test: MongoDB Atlas + Flask imports"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Testing MongoDB Atlas connection...")
from database.db import DatabaseManager
db = DatabaseManager()
stats = db.get_cache_stats()
print("DB stats:", stats)

print("\nTesting Flask imports...")
from flask import Flask
from flask_cors import CORS
print("Flask OK")

print("\nAll checks passed. Run the server with:")
print("  py -3 backend/app.py")
