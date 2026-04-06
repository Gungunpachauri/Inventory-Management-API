from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL= "mongodb://localhost:27017"

client = AsyncIOMotorClient(MONGO_URL)

db= client["fastapi_db"]
user_collection = db["users"]
product_collection = db["products"]