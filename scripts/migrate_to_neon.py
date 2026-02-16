
import os
import subprocess
import sys
from urllib.parse import urlparse

def migrate_to_neon():
    """
    Migrates local Postgres data to Neon (Serverless Postgres).
    Prerequisites: 
    1. pg_dump installed locally.
    2. .env file with DATABASE_URL (local) and NEON_DATABASE_URL (remote).
    """
    print("🚀 Starting Migration to Neon Serverless Postgres...")
    
    # 1. Get Database URLs
    local_db_url = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5433/course_db")
    neon_db_url = os.getenv("NEON_DATABASE_URL")
    
    if not neon_db_url:
        print("❌ Error: NEON_DATABASE_URL not found in environment.")
        print("Please add it to .env or export it.")
        sys.exit(1)

    print(f"📍 Local DB: {local_db_url}")
    print(f"☁️  Neon DB: {neon_db_url.split('@')[1]}") # Hiding credentials for log safety

    # 2. Dump Local Data (Schema + Data)
    dump_file = "course_search_dump.sql"
    print("📦 Dumping local database...")
    
    # Parse local URL for pg_dump args if needed, or just let pg_dump handle connection string
    try:
        # PGPASSWORD env var is safest way to pass password to pg_dump
        parsed = urlparse(local_db_url)
        env = os.environ.copy()
        if parsed.password:
            env["PGPASSWORD"] = parsed.password
            
        subprocess.run(
            [
                "pg_dump",
                "-h", parsed.hostname or "localhost",
                "-p", str(parsed.port or 5432),
                "-U", parsed.username or "user",
                "-d", parsed.path[1:] or "course_db",
                "--no-owner",  # Important for cloud migrations
                "--no-acl",
                "-f", dump_file
            ],
            check=True,
            env=env
        )
        print("✅ Dump successful.")
    except subprocess.CalledProcessError as e:
        print(f"❌ Dump failed: {e}")
        sys.exit(1)

    # 3. Restore to Neon
    print("restore to Neon...")
    try:
        # Use psql to restore
        # Neon URLs usually look like postgres://user:pass@ep-xyz.region.neon.tech/neondb?sslmode=require
        subprocess.run(
            ["psql", neon_db_url, "-f", dump_file],
            check=True
        )
        print("✅ Restore successful!")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Restore failed: {e}")
        sys.exit(1)
        
    # Cleanup
    os.remove(dump_file)
    print("🎉 Migration Complete! Update DATABASE_URL in .env to use Neon.")

if __name__ == "__main__":
    migrate_to_neon()
