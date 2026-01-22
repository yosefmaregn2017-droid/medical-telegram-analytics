{{ config(
    materialized='table',
    schema='marts'
) }}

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
    FROM {{ ref('stg_telegram_messages') }}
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
    -- Classify channel type
    CASE 
        WHEN LOWER(channel_name) LIKE '%pharm%' OR LOWER(channel_name) LIKE '%med%' THEN 'Pharmaceutical'
        WHEN LOWER(channel_name) LIKE '%cosmetic%' OR LOWER(channel_name) LIKE '%beauty%' THEN 'Cosmetics'
        ELSE 'Medical'
    END as channel_type
FROM channel_stats

{{ config(
    materialized='table',
    schema='marts'
) }}

WITH date_series AS (
    SELECT generate_series(
        (SELECT MIN(DATE(message_date)) FROM {{ ref('stg_telegram_messages') }}),
        (SELECT MAX(DATE(message_date)) FROM {{ ref('stg_telegram_messages') }}),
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
FROM date_series