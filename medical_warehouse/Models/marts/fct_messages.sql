{{ config(
    materialized='table',
    schema='marts'
) }}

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
FROM {{ ref('stg_telegram_messages') }} stm
LEFT JOIN {{ ref('dim_channels') }} dc 
    ON stm.channel_name = dc.channel_name
LEFT JOIN {{ ref('dim_dates') }} dd 
    ON DATE(stm.message_date) = dd.full_date