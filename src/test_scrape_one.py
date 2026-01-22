import asyncio
import os
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from telethon import TelegramClient

load_dotenv()

API_ID = int(os.getenv("TELEGRAM_API_ID"))
API_HASH = os.getenv("TELEGRAM_API_HASH")
SESSION_NAME = os.getenv("TELEGRAM_SESSION", "telegram_scraper")

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
IMAGE_DIR = DATA_DIR / "images"

async def scrape_one_channel():
    """Test scraping from one channel (CheMed) for last 1 day."""
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    
    async with client:
        # Just test with one channel
        channel_url = "https://t.me/CheMed123"
        
        try:
            entity = await client.get_entity(channel_url)
            channel_name = entity.title
            print(f"📡 Scraping: {channel_name}")
            
            messages = []
            async for message in client.iter_messages(entity, limit=10):  # Only 10 messages for test
                msg_data = {
                    "message_id": message.id,
                    "channel_name": channel_name,
                    "channel_url": channel_url,
                    "message_date": message.date.isoformat(),
                    "message_text": message.text or "",
                    "has_media": bool(message.media),
                    "views": message.views or 0,
                    "forwards": message.forwards or 0,
                }
                
                # Download image if exists
                if message.media and hasattr(message.media, 'photo'):
                    try:
                        img_dir = IMAGE_DIR / channel_name
                        img_dir.mkdir(parents=True, exist_ok=True)
                        image_path = img_dir / f"{message.id}.jpg"
                        await client.download_media(message.media, file=image_path)
                        msg_data["image_path"] = str(image_path)
                        print(f"  ✅ Downloaded image: {image_path.name}")
                    except Exception as e:
                        print(f"  ❌ Failed to download image: {e}")
                        msg_data["image_path"] = None
                else:
                    msg_data["image_path"] = None
                
                messages.append(msg_data)
                print(f"  📝 Message {message.id}: {message.text[:50] if message.text else 'No text'}")
            
            # Save to JSON
            if messages:
                today = datetime.now().date()
                date_dir = DATA_DIR / "telegram_messages" / str(today)
                date_dir.mkdir(parents=True, exist_ok=True)
                file_path = date_dir / f"{channel_name}.json"
                
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(messages, f, indent=2, ensure_ascii=False)
                
                print(f"\n✅ Saved {len(messages)} messages to {file_path}")
            else:
                print("\n⚠️  No messages scraped.")
                
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(scrape_one_channel())