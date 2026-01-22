"""
Create database and schema.
"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from dotenv import load_dotenv
import os

load_dotenv()

def create_database():
    """Create database if it doesn't exist."""
    try:
        # Connect to default postgres database to create our db
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            database="postgres",  # Connect to default db
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Check if database exists
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", 
                   (os.getenv("DB_NAME"),))
        exists = cur.fetchone()
        
        if not exists:
            cur.execute(f'CREATE DATABASE {os.getenv("DB_NAME")};')
            print(f"✅ Created database '{os.getenv('DB_NAME')}'")
        else:
            print(f"✅ Database '{os.getenv('DB_NAME')}' already exists")
        
        cur.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating database: {e}")
        return False

if __name__ == "__main__":
    create_database()