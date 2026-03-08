import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv("backend/.env")

async def check_db():
    client = AsyncIOMotorClient(os.getenv('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.getenv('DB_NAME', 'psbet_database')]
    
    # Check if users collection exists
    collections = await db.list_collection_names()
    print(f"Collections: {collections}\n")
    
    # Check users
    users = await db.users.find({}).to_list(10)
    print(f"Users in DB ({len(users)}):")
    for user in users:
        print(f"  - ID: {user.get('id')} | Username: {user.get('username')} | Balance: {user.get('wallet_balance')}")
    
    # Check test user we're using
    test_id = "69a89855b878df075d5de606"  
    found = await db.users.find_one({"id": test_id})
    print(f"\nTest user {test_id} exists: {found is not None}")
    if found:
        print(f"  Found: {found.get('username')} - Balance: {found.get('wallet_balance')}")
    else:
        print("  NOT FOUND - This is the problem!")

asyncio.run(check_db())
