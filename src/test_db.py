"""
Test PostgreSQL database connection.
"""
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

try:
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )
    print("✅ Connected to PostgreSQL")
    
    # Create database if not exists
    with conn.cursor() as cur:
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        print(f"PostgreSQL version: {version}")
        
        # Check if database exists
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (os.getenv("DB_NAME"),))
        if not cur.fetchone():
            print(f"Database '{os.getenv('DB_NAME')}' does not exist, creating...")
            conn.autocommit = True
            cur.execute(f"CREATE DATABASE {os.getenv('DB_NAME')};")
            print("Database created")
    
    conn.close()
    
except Exception as e:
    print(f"❌ Connection failed: {e}")