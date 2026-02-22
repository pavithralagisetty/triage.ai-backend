from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGODB_URI, MONGODB_DB_NAME
import logging

log = logging.getLogger("database")

client: AsyncIOMotorClient = None
db = None


async def connect_db():
    global client, db
    log.info("Connecting to MongoDB Atlas...")
    client = AsyncIOMotorClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
    db = client[MONGODB_DB_NAME]
    try:
        await client.admin.command("ping")
        log.info(f"MongoDB connected — db: '{MONGODB_DB_NAME}'")
    except Exception as e:
        log.warning(f"MongoDB ping failed (will retry on first request): {e}")


async def close_db():
    global client
    if client:
        client.close()
        log.info("MongoDB connection closed.")


def get_db():
    return db
