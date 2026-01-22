"""
Load YOLO detection results into PostgreSQL.
"""
import os
import csv
import json
import psycopg2
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

def create_yolo_table():
    """Create table for YOLO detection results."""
    sql = """
    CREATE SCHEMA IF NOT EXISTS enrichment;
    
    DROP TABLE IF EXISTS enrichment.yolo_detections;
    
    CREATE TABLE enrichment.yolo_detections (
        detection_id SERIAL PRIMARY KEY,
        message_id INTEGER,
        channel_name TEXT,
        image_path TEXT,
        detected_classes TEXT,
        confidence_avg NUMERIC(4,3),
        image_category VARCHAR(20),
        processed_at TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(message_id, channel_name)
    );
    
    CREATE INDEX idx_yolo_category ON enrichment.yolo_detections(image_category);
    CREATE INDEX idx_yolo_channel ON enrichment.yolo_detections(channel_name);
    """
    
    conn = get_connection()
    conn.autocommit = True
    cur = conn.cursor()
    
    try:
        cur.execute(sql)
        print("✅ Created enrichment.yolo_detections table")
    except Exception as e:
        print(f"❌ Error creating table: {e}")
    finally:
        cur.close()
        conn.close()

def load_yolo_data():
    """Load YOLO results from CSV into database."""
    csv_path = Path("data/processed/yolo/detections.csv")
    
    if not csv_path.exists():
        print(f"❌ YOLO results not found: {csv_path}")
        return 0
    
    conn = get_connection()
    cur = conn.cursor()
    
    loaded = 0
    skipped = 0
    
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                # Check if already exists
                cur.execute("""
                    SELECT 1 FROM enrichment.yolo_detections 
                    WHERE message_id = %s AND channel_name = %s
                """, (row['message_id'], row['channel_name']))
                
                if cur.fetchone():
                    skipped += 1
                    continue
                
                # Insert new detection
                cur.execute("""
                    INSERT INTO enrichment.yolo_detections 
                    (message_id, channel_name, image_path, detected_classes, 
                     confidence_avg, image_category, processed_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    row['message_id'],
                    row['channel_name'],
                    row['image_path'],
                    row['detected_classes'],
                    float(row['confidence_avg']),
                    row['image_category'],
                    row['processed_at']
                ))
                loaded += 1
        
        conn.commit()
        print(f"✅ Loaded {loaded} YOLO detections to database")
        print(f"   Skipped {skipped} duplicates")
        
    except Exception as e:
        print(f"❌ Error loading YOLO data: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()
    
    return loaded

def create_fct_image_detections():
    """Create fact table joining messages with YOLO detections."""
    sql = """
    DROP TABLE IF EXISTS marts.fct_image_detections;
    
    CREATE TABLE marts.fct_image_detections AS
    SELECT 
        fm.message_id,
        fm.channel_key,
        fm.date_key,
        yd.image_category,
        yd.detected_classes,
        yd.confidence_avg,
        fm.has_image,
        fm.view_count,
        fm.forward_count,
        yd.processed_at as detection_time
    FROM marts.fct_messages fm
    LEFT JOIN enrichment.yolo_detections yd 
        ON fm.message_id = yd.message_id 
        AND (SELECT channel_name FROM marts.dim_channels dc WHERE dc.channel_key = fm.channel_key) = yd.channel_name
    WHERE fm.has_image = TRUE;
    
    ALTER TABLE marts.fct_image_detections ADD PRIMARY KEY (message_id);
    
    -- Add foreign keys
    ALTER TABLE marts.fct_image_detections 
    ADD CONSTRAINT fk_image_channels 
    FOREIGN KEY (channel_key) REFERENCES marts.dim_channels(channel_key);
    
    ALTER TABLE marts.fct_image_detections 
    ADD CONSTRAINT fk_image_dates 
    FOREIGN KEY (date_key) REFERENCES marts.dim_dates(date_key);
    
    CREATE INDEX idx_image_category ON marts.fct_image_detections(image_category);
    CREATE INDEX idx_image_channel ON marts.fct_image_detections(channel_key);
    """
    
    conn = get_connection()
    conn.autocommit = True
    cur = conn.cursor()
    
    try:
        cur.execute(sql)
        print("✅ Created marts.fct_image_detections table")
        
        # Count rows
        cur.execute("SELECT COUNT(*) FROM marts.fct_image_detections")
        count = cur.fetchone()[0]
        print(f"   Total image detections: {count}")
        
    except Exception as e:
        print(f"❌ Error creating image detections table: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("Loading YOLO Results to Database")
    print("=" * 60)
    
    create_yolo_table()
    load_yolo_data()
    create_fct_image_detections()
    
    print("=" * 60)