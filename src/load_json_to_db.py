"""
Load scraped JSON files into PostgreSQL raw.telegram_messages table.
"""
import os
import json
import psycopg2
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    """Create and return database connection."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

def ensure_raw_table():
    """Ensure raw.telegram_messages table exists."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
    CREATE SCHEMA IF NOT EXISTS raw;
    
    CREATE TABLE IF NOT EXISTS raw.telegram_messages (
        id SERIAL PRIMARY KEY,
        message_id INTEGER,
        channel_name TEXT,
        channel_url TEXT,
        message_date TIMESTAMP,
        message_text TEXT,
        has_media BOOLEAN,
        views INTEGER DEFAULT 0,
        forwards INTEGER DEFAULT 0,
        image_path TEXT,
        scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        raw_data JSONB,
        UNIQUE(message_id, channel_name)  -- Prevent duplicates
    );
    """)
    
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Ensured raw.telegram_messages table exists")

def load_json_files():
    """Find and load all JSON files from data lake."""
    data_dir = Path("data/raw/telegram_messages")
    
    if not data_dir.exists():
        print(f"❌ Data directory not found: {data_dir}")
        return 0
    
    json_files = list(data_dir.rglob("*.json"))
    print(f"Found {len(json_files)} JSON files to load")
    
    if not json_files:
        print("No JSON files found. Run scraper first.")
        return 0
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    total_loaded = 0
    total_skipped = 0
    
    for json_file in json_files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                messages = json.load(f)
            
            if not isinstance(messages, list):
                messages = [messages]
            
            for msg in messages:
                # Check if message already exists
                cur.execute("""
                    SELECT 1 FROM raw.telegram_messages 
                    WHERE message_id = %s AND channel_name = %s
                """, (msg.get("message_id"), msg.get("channel_name")))
                
                if cur.fetchone():
                    total_skipped += 1
                    continue
                
                # Insert message
                cur.execute("""
                    INSERT INTO raw.telegram_messages 
                    (message_id, channel_name, channel_url, message_date, 
                     message_text, has_media, views, forwards, image_path, raw_data)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    msg.get("message_id"),
                    msg.get("channel_name"),
                    msg.get("channel_url"),
                    msg.get("message_date"),
                    msg.get("message_text"),
                    msg.get("has_media", False),
                    msg.get("views", 0),
                    msg.get("forwards", 0),
                    msg.get("image_path"),
                    json.dumps(msg)  # Store full raw data as JSONB
                ))
                total_loaded += 1
            
            print(f"  ✅ Loaded {json_file} ({len(messages)} messages)")
            
        except json.JSONDecodeError as e:
            print(f"  ❌ JSON error in {json_file}: {e}")
        except Exception as e:
            print(f"  ❌ Error loading {json_file}: {e}")
    
    conn.commit()
    
    print(f"\n📊 Summary:")
    print(f"  Total messages loaded: {total_loaded}")
    print(f"  Total duplicates skipped: {total_skipped}")
    
    cur.close()
    conn.close()
    
    return total_loaded

if __name__ == "__main__":
    print("=" * 60)
    print("Loading JSON data into PostgreSQL")
    print("=" * 60)
    
    ensure_raw_table()
    loaded = load_json_files()
    
    if loaded > 0:
        # Verify count
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM raw.telegram_messages;")
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        
        print(f"✅ Total messages in raw.telegram_messages: {count}")
    else:
        print("⚠️  No new messages loaded.")
    
    print("=" * 60)