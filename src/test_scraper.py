import asyncio
import os
from dotenv import load_dotenv
from telethon import TelegramClient

# Load .env from parent directory
load_dotenv()

print("API_ID:", os.getenv("TELEGRAM_API_ID"))
print("API_HASH:", os.getenv("TELEGRAM_API_HASH"))

async def test_connection():
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")
    
    if not api_id or not api_hash:
        print("❌ Missing API credentials in .env")
        return
    
    client = TelegramClient("test_session", int(api_id), api_hash)
    await client.start()
    print("✅ Connected to Telegram API")
    me = await client.get_me()
    print(f"Logged in as: {me.first_name} ({me.username})")
    await client.disconnect()

if __name__ == "__main__":
    asyncio.run(test_connection())