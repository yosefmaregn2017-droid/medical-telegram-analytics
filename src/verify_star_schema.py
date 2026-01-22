import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    database=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD")
)

cur = conn.cursor()

print("📊 Star Schema Verification")
print("=" * 60)

# List tables
cur.execute("""
    SELECT table_schema, table_name 
    FROM information_schema.tables 
    WHERE table_schema IN ('staging', 'marts')
    ORDER BY table_schema, table_name;
""")

print("Tables created:")
for schema, table in cur.fetchall():
    cur2 = conn.cursor()
    cur2.execute(f"SELECT COUNT(*) FROM {schema}.{table}")
    count = cur2.fetchone()[0]
    print(f"  {schema}.{table}: {count} rows")
    cur2.close()

# Sample data
print("\n📈 Sample from fct_messages (joined with dimensions):")
cur.execute("""
    SELECT 
        fm.message_id,
        dc.channel_name,
        dd.full_date,
        LEFT(fm.message_text, 50) as preview,
        fm.view_count,
        fm.forward_count,
        fm.has_image
    FROM marts.fct_messages fm
    JOIN marts.dim_channels dc ON fm.channel_key = dc.channel_key
    JOIN marts.dim_dates dd ON fm.date_key = dd.date_key
    ORDER BY dd.full_date DESC, fm.view_count DESC
    LIMIT 5;
""")

for row in cur.fetchall():
    print(f"  {row[1]} | {row[2]} | Views: {row[4]} | {row[3]}...")

print("\n🏆 Top channels by views:")
cur.execute("""
    SELECT 
        dc.channel_name,
        COUNT(*) as post_count,
        SUM(fm.view_count) as total_views,
        AVG(fm.view_count) as avg_views
    FROM marts.fct_messages fm
    JOIN marts.dim_channels dc ON fm.channel_key = dc.channel_key
    GROUP BY dc.channel_name
    ORDER BY total_views DESC;
""")

for row in cur.fetchall():
    print(f"  {row[0]}: {row[1]} posts, {row[2]} total views")

cur.close()
conn.close()