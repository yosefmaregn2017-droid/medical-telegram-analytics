"""
Run SQL transformations to create staging and mart tables.
"""
import os
import psycopg2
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

def create_staging_schema():
    """Create staging schema and tables."""
    sql = """
    -- Create staging schema
    CREATE SCHEMA IF NOT EXISTS staging;
    
    -- Create staging telegram messages table
    DROP TABLE IF EXISTS staging.stg_telegram_messages;
    CREATE TABLE staging.stg_telegram_messages AS
    SELECT 
        message_id,
        channel_name,
        channel_url,
        message_date::timestamp,
        message_text,
        CASE WHEN has_media THEN TRUE ELSE FALSE END as has_media,
        COALESCE(views, 0) as views,
        COALESCE(forwards, 0) as forwards,
        image_path,
        scraped_at::timestamp,
        -- Add calculated fields
        LENGTH(message_text) as message_length,
        CASE WHEN image_path IS NOT NULL THEN TRUE ELSE FALSE END as has_image
    FROM raw.telegram_messages
    WHERE message_text IS NOT NULL 
      AND message_text != '';
    
    -- Add primary key
    ALTER TABLE staging.stg_telegram_messages ADD PRIMARY KEY (message_id, channel_name);
    
    -- Create indexes
    CREATE INDEX idx_stg_channel ON staging.stg_telegram_messages(channel_name);
    CREATE INDEX idx_stg_date ON staging.stg_telegram_messages(message_date);
    """
    
    conn = get_connection()
    conn.autocommit = True
    cur = conn.cursor()
    
    try:
        cur.execute(sql)
        print("✅ Created staging.stg_telegram_messages")
        
        # Count rows
        cur.execute("SELECT COUNT(*) FROM staging.stg_telegram_messages")
        count = cur.fetchone()[0]
        print(f"  Rows: {count}")
        
    except Exception as e:
        print(f"❌ Error creating staging: {e}")
    finally:
        cur.close()
        conn.close()

def create_dim_tables():
    """Create dimension tables."""
    sql = """
    -- Create marts schema
    CREATE SCHEMA IF NOT EXISTS marts;
    
    -- dim_channels
    DROP TABLE IF EXISTS marts.dim_channels;
    CREATE TABLE marts.dim_channels AS
    WITH channel_stats AS (
        SELECT 
            channel_name,
            channel_url,
            MIN(message_date) as first_post_date,
            MAX(message_date) as last_post_date,
            COUNT(*) as total_posts,
            AVG(views) as avg_views,
            AVG(forwards) as avg_forwards,
            SUM(CASE WHEN has_image THEN 1 ELSE 0 END) as total_images
        FROM staging.stg_telegram_messages
        GROUP BY channel_name, channel_url
    )
    SELECT 
        ROW_NUMBER() OVER (ORDER BY channel_name) as channel_key,
        channel_name,
        channel_url,
        first_post_date,
        last_post_date,
        total_posts,
        ROUND(avg_views::numeric, 2) as avg_views,
        ROUND(avg_forwards::numeric, 2) as avg_forwards,
        total_images,
        -- Classify channel type based on name/content
        CASE 
            WHEN LOWER(channel_name) LIKE '%pharm%' OR LOWER(channel_name) LIKE '%med%' THEN 'Pharmaceutical'
            WHEN LOWER(channel_name) LIKE '%cosmetic%' OR LOWER(channel_name) LIKE '%beauty%' THEN 'Cosmetics'
            ELSE 'Medical'
        END as channel_type
    FROM channel_stats;
    
    ALTER TABLE marts.dim_channels ADD PRIMARY KEY (channel_key);
    
    -- dim_dates (date dimension table)
    DROP TABLE IF EXISTS marts.dim_dates;
    CREATE TABLE marts.dim_dates AS
    WITH date_series AS (
        SELECT generate_series(
            (SELECT MIN(DATE(message_date)) FROM staging.stg_telegram_messages),
            (SELECT MAX(DATE(message_date)) FROM staging.stg_telegram_messages),
            '1 day'::interval
        )::date as full_date
    )
    SELECT 
        TO_CHAR(full_date, 'YYYYMMDD')::integer as date_key,
        full_date,
        EXTRACT(DOW FROM full_date) as day_of_week,
        TO_CHAR(full_date, 'Day') as day_name,
        EXTRACT(WEEK FROM full_date) as week_of_year,
        EXTRACT(MONTH FROM full_date) as month,
        TO_CHAR(full_date, 'Month') as month_name,
        EXTRACT(QUARTER FROM full_date) as quarter,
        EXTRACT(YEAR FROM full_date) as year,
        CASE WHEN EXTRACT(DOW FROM full_date) IN (0, 6) THEN TRUE ELSE FALSE END as is_weekend
    FROM date_series;
    
    ALTER TABLE marts.dim_dates ADD PRIMARY KEY (date_key);
    CREATE INDEX idx_dim_dates_full ON marts.dim_dates(full_date);
    
    -- fct_messages (fact table)
    DROP TABLE IF EXISTS marts.fct_messages;
    CREATE TABLE marts.fct_messages AS
    SELECT 
        stm.message_id,
        dc.channel_key,
        dd.date_key,
        stm.message_text,
        stm.message_length,
        stm.views as view_count,
        stm.forwards as forward_count,
        stm.has_image,
        stm.image_path,
        stm.scraped_at
    FROM staging.stg_telegram_messages stm
    LEFT JOIN marts.dim_channels dc 
        ON stm.channel_name = dc.channel_name
    LEFT JOIN marts.dim_dates dd 
        ON DATE(stm.message_date) = dd.full_date;
    
    ALTER TABLE marts.fct_messages ADD PRIMARY KEY (message_id, channel_key);
    
    -- Create foreign key constraints
    ALTER TABLE marts.fct_messages 
    ADD CONSTRAINT fk_fct_channels 
    FOREIGN KEY (channel_key) REFERENCES marts.dim_channels(channel_key);
    
    ALTER TABLE marts.fct_messages 
    ADD CONSTRAINT fk_fct_dates 
    FOREIGN KEY (date_key) REFERENCES marts.dim_dates(date_key);
    """
    
    conn = get_connection()
    conn.autocommit = True
    cur = conn.cursor()
    
    try:
        cur.execute(sql)
        print("✅ Created dimension and fact tables in marts schema")
        
        # Count rows
        cur.execute("SELECT COUNT(*) FROM marts.fct_messages")
        fact_count = cur.fetchone()[0]
        print(f"  Fact rows: {fact_count}")
        
        cur.execute("SELECT COUNT(*) FROM marts.dim_channels")
        channel_count = cur.fetchone()[0]
        print(f"  Channels: {channel_count}")
        
        cur.execute("SELECT COUNT(*) FROM marts.dim_dates")
        date_count = cur.fetchone()[0]
        print(f"  Dates: {date_count}")
        
    except Exception as e:
        print(f"❌ Error creating marts: {e}")
    finally:
        cur.close()
        conn.close()

def run_data_tests():
    """Run basic data quality tests."""
    tests = [
        ("No future dates", 
         "SELECT COUNT(*) FROM staging.stg_telegram_messages WHERE message_date > NOW()"),
        
        ("No negative views", 
         "SELECT COUNT(*) FROM staging.stg_telegram_messages WHERE views < 0"),
        
        ("No negative forwards", 
         "SELECT COUNT(*) FROM staging.stg_telegram_messages WHERE forwards < 0"),
        
        ("All channels in dim table", 
         "SELECT COUNT(*) FROM staging.stg_telegram_messages stm LEFT JOIN marts.dim_channels dc ON stm.channel_name = dc.channel_name WHERE dc.channel_key IS NULL"),
        
        ("All dates in dim table", 
         "SELECT COUNT(*) FROM staging.stg_telegram_messages stm LEFT JOIN marts.dim_dates dd ON DATE(stm.message_date) = dd.full_date WHERE dd.date_key IS NULL")
    ]
    
    conn = get_connection()
    cur = conn.cursor()
    
    print("\n🔍 Running data quality tests:")
    
    all_pass = True
    for test_name, query in tests:
        cur.execute(query)
        count = cur.fetchone()[0]
        if count == 0:
            print(f"  ✅ {test_name}: PASS")
        else:
            print(f"  ❌ {test_name}: FAIL ({count} issues)")
            all_pass = False
    
    cur.close()
    conn.close()
    
    return all_pass

if __name__ == "__main__":
    print("=" * 60)
    print("Running SQL Transformations")
    print("=" * 60)
    
    create_staging_schema()
    create_dim_tables()
    
    if run_data_tests():
        print("\n✅ All data quality tests passed!")
    else:
        print("\n⚠️  Some tests failed. Check data quality.")
    
    print("=" * 60)