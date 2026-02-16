
import sys
import os
import sqlalchemy
from sqlalchemy import create_engine, text
from collections import defaultdict

# Add backend to path
sys.path.append('/app')

from app.database import SessionLocal
from app.models import Course

def get_prefixes():
    db = SessionLocal()
    try:
        # We need to query direct SQL or use the model if we can.
        # The model is `Course` (from app.models) but the DB table is `courses`.
        # The ID is like "CSCI-UA 101"
        
        result = db.execute(text("SELECT id FROM courses"))
        courses = result.fetchall()
        
        prefixes = defaultdict(int)
        school_suffixes = defaultdict(set)
        
        for row in courses:
            course_id = row[0]
            parts = course_id.split("-")
            if len(parts) > 1:
                prefix = parts[0]
                # part[1] is like "UA 101", so split by space
                suffix_part = parts[1].strip().split(" ")
                if suffix_part:
                    school_suffix = suffix_part[0]
                    prefixes[prefix] += 1
                    school_suffixes[prefix].add(school_suffix)
                    
        # Sort by count desc
        sorted_prefixes = sorted(prefixes.items(), key=lambda x: x[1], reverse=True)
        
        print(f"{'Prefix':<10} | {'Count':<6} | {'Schools'}")
        print("-" * 40)
        for p, count in sorted_prefixes:
            schools = ", ".join(sorted(list(school_suffixes[p])))
            print(f"{p:<10} | {count:<6} | {schools}")
            
    finally:
        db.close()

if __name__ == "__main__":
    get_prefixes()
