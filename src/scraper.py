"""
Telegram Scraper for Ethiopian Medical Channels
Extracts messages and images from public Telegram channels.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from telethon import TelegramClient

# Load environment variables
load_dotenv()

# Configuration
API_ID = int(os.getenv("TELEGRAM_API_ID"))
API_HASH = os.getenv("TELEGRAM_API_HASH")
SESSION_NAME = os.getenv("TELEGRAM_SESSION", "telegram_scraper")

# Target channels (from project brief)
CHANNELS = [
    "https://t.me/CheMed123",           # Medical products
    "https://t.me/lobelia4cosmetics",   # Cosmetics and health products
    "https://t.me/tikvahpharma",        # Pharmaceuticals
    # Additional channels can be added from et.tgstat.com/medicine
]

# Scraping parameters
DAYS_BACK = 7          # Scrape last 7 days
MESSAGES_LIMIT = 1000  # Max messages per channel
RATE_LIMIT_DELAY = 1   # Seconds between API calls

# Base paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
IMAGE_DIR = DATA_DIR / "images"
LOG_DIR = BASE_DIR / "logs"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "scraper.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


async def scrape_channel(client, channel_url, days_back=DAYS_BACK, limit=MESSAGES_LIMIT):
    """
    Scrape messages from a Telegram channel.
    
    Args:
        client: TelegramClient instance
        channel_url: URL of the channel
        days_back: Number of past days to scrape
        limit: Maximum number of messages to fetch
    
    Returns:
        List of message dictionaries
    """
    messages = []
    try:
        entity = await client.get_entity(channel_url)
        channel_name = entity.title
        logger.info(f"Scraping channel: {channel_name} ({channel_url})")

        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)

        message_count = 0
        async for message in client.iter_messages(
            entity,
            offset_date=end_date,
            reverse=True,
            limit=limit,
            wait_time=RATE_LIMIT_DELAY
        ):
            # Stop if message is older than start_date
            if message.date.replace(tzinfo=None) < start_date:
                logger.debug(f"Reached start date {start_date}, stopping")
                break

            # Skip empty messages
            if not message.text and not message.media:
                continue

            msg_data = {
                "message_id": message.id,
                "channel_name": channel_name,
                "channel_url": channel_url,
                "message_date": message.date.isoformat(),
                "message_text": message.text or "",
                "has_media": bool(message.media),
                "views": message.views or 0,
                "forwards": message.forwards or 0,
                "scraped_at": datetime.now().isoformat()
            }

            # Handle media (images)
            if message.media and hasattr(message.media, 'photo'):
                try:
                    # Create channel-specific image directory
                    channel_image_dir = IMAGE_DIR / channel_name
                    channel_image_dir.mkdir(parents=True, exist_ok=True)
                    
                    image_path = channel_image_dir / f"{message.id}.jpg"
                    await client.download_media(message.media, file=image_path)
                    msg_data["image_path"] = str(image_path.relative_to(BASE_DIR))
                    logger.debug(f"Downloaded image: {image_path}")
                except Exception as e:
                    logger.error(f"Failed to download image for message {message.id}: {e}")
                    msg_data["image_path"] = None
            else:
                msg_data["image_path"] = None

            messages.append(msg_data)
            message_count += 1
            
            # Log progress every 20 messages
            if message_count % 20 == 0:
                logger.info(f"Scraped {message_count} messages from {channel_name}")

        logger.info(f"Scraped {len(messages)} messages from {channel_name}")
        return messages

    except Exception as e:
        logger.error(f"Error scraping {channel_url}: {e}", exc_info=True)
        return []


def save_messages(messages, channel_name):
    """
    Save messages to JSON file with partitioned structure.
    
    Args:
        messages: List of message dictionaries
        channel_name: Name of the channel
    """
    if not messages:
        logger.warning(f"No messages to save for {channel_name}")
        return

    # Group messages by date
    messages_by_date = {}
    for msg in messages:
        try:
            msg_date = datetime.fromisoformat(msg["message_date"]).date()
            if msg_date not in messages_by_date:
                messages_by_date[msg_date] = []
            messages_by_date[msg_date].append(msg)
        except ValueError as e:
            logger.error(f"Invalid date format in message {msg.get('message_id')}: {e}")
            continue

    # Save each date's messages to separate file
    for msg_date, date_messages in messages_by_date.items():
        date_dir = DATA_DIR / "telegram_messages" / str(msg_date)
        date_dir.mkdir(parents=True, exist_ok=True)

        file_path = date_dir / f"{channel_name}.json"
        
        # Load existing messages if file exists
        existing_data = []
        if file_path.exists():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    existing_data = json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not read {file_path}: {e}, starting fresh")

        # Merge and deduplicate by message_id
        existing_ids = {msg["message_id"] for msg in existing_data}
        new_messages = [msg for msg in date_messages if msg["message_id"] not in existing_ids]
        
        if new_messages:
            existing_data.extend(new_messages)
            
            # Save back
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved {len(new_messages)} new messages for {channel_name} on {msg_date}")
        else:
            logger.debug(f"No new messages for {channel_name} on {msg_date}")


async def main():
    """Main scraping function."""
    logger.info("=" * 60)
    logger.info("Starting Telegram scraper")
    logger.info(f"Channels to scrape: {len(CHANNELS)}")
    logger.info(f"Date range: Last {DAYS_BACK} days")
    logger.info("=" * 60)
    
    # Create Telegram client
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    
    try:
        async with client:
            # Scrape each channel
            for idx, channel_url in enumerate(CHANNELS, 1):
                logger.info(f"[{idx}/{len(CHANNELS)}] Processing {channel_url}")
                
                messages = await scrape_channel(client, channel_url, DAYS_BACK, MESSAGES_LIMIT)
                
                if messages:
                    channel_name = messages[0]["channel_name"]
                    save_messages(messages, channel_name)
                else:
                    logger.warning(f"No messages scraped from {channel_url}")
                
                # Brief pause between channels
                if idx < len(CHANNELS):
                    logger.info("Waiting 2 seconds before next channel...")
                    await asyncio.sleep(2)
    
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error in main: {e}", exc_info=True)
    finally:
        logger.info("=" * 60)
        logger.info("Scraping completed")
        logger.info("=" * 60)


if __name__ == "__main__":
    import asyncio
    
    # Check session file
    session_file = Path(f"{SESSION_NAME}.session")
    if session_file.exists():
        logger.info(f"Using existing session file: {session_file}")
    else:
        logger.info("No session file found. You will be prompted to login.")
    
    # Run scraper
    asyncio.run(main())