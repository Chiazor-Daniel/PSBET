"""
Seed data script for PSBET Arena
Populates the database with sample data for testing
"""
import asyncio
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
import os
from bson import ObjectId

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongo:27017/")
DB_NAME = os.getenv("DB_NAME", "psbet_arena")

async def seed_database():
    """Seed the database with sample data"""
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    print("🌱 Starting database seeding...")
    
    # Clear existing data
    print("🗑️  Clearing existing data...")
    await db.users.delete_many({})
    await db.matches.delete_many({})
    await db.tournaments.delete_many({})
    await db.disputes.delete_many({})
    await db.chat_messages.delete_many({})
    await db.wallet_transactions.delete_many({})
    await db.platform_earnings.delete_many({})
    
    # Create users
    print("👥 Creating users...")
    hashed_password = pwd_context.hash("password123")
    
    users = [
        {
            "_id": ObjectId(),
            "email": "admin@psbet.com",
            "username": "admin",
            "hashed_password": hashed_password,
            "psn_id": "admin_psn",
            "wallet_balance": 1000.0,
            "total_won": 500.0,
            "total_lost": 200.0,
            "matches_played": 15,
            "matches_won": 10,
            "is_admin": True,
            "is_support": False,
            "created_at": datetime.utcnow() - timedelta(days=90)
        },
        {
            "_id": ObjectId(),
            "email": "support@psbet.com",
            "username": "support",
            "hashed_password": hashed_password,
            "psn_id": "support_psn",
            "wallet_balance": 500.0,
            "total_won": 200.0,
            "total_lost": 100.0,
            "matches_played": 8,
            "matches_won": 5,
            "is_admin": False,
            "is_support": True,
            "created_at": datetime.utcnow() - timedelta(days=60)
        },
        {
            "_id": ObjectId(),
            "email": "player1@example.com",
            "username": "ProGamer123",
            "hashed_password": hashed_password,
            "psn_id": "ProGamer123_PSN",
            "wallet_balance": 250.0,
            "total_won": 800.0,
            "total_lost": 300.0,
            "matches_played": 25,
            "matches_won": 18,
            "is_admin": False,
            "is_support": False,
            "created_at": datetime.utcnow() - timedelta(days=45)
        },
        {
            "_id": ObjectId(),
            "email": "player2@example.com",
            "username": "ElitePlayer",
            "hashed_password": hashed_password,
            "psn_id": "ElitePlayer_PSN",
            "wallet_balance": 150.0,
            "total_won": 600.0,
            "total_lost": 400.0,
            "matches_played": 20,
            "matches_won": 12,
            "is_admin": False,
            "is_support": False,
            "created_at": datetime.utcnow() - timedelta(days=30)
        },
        {
            "_id": ObjectId(),
            "email": "player3@example.com",
            "username": "CasualGamer",
            "hashed_password": hashed_password,
            "psn_id": "CasualGamer_PSN",
            "wallet_balance": 75.0,
            "total_won": 200.0,
            "total_lost": 250.0,
            "matches_played": 12,
            "matches_won": 5,
            "is_admin": False,
            "is_support": False,
            "created_at": datetime.utcnow() - timedelta(days=15)
        }
    ]
    
    await db.users.insert_many(users)
    print(f"✅ Created {len(users)} users")
    
    # Get user IDs for reference
    admin_id = users[0]["_id"]
    support_id = users[1]["_id"]
    player1_id = users[2]["_id"]
    player2_id = users[3]["_id"]
    player3_id = users[4]["_id"]
    
    # Create matches
    print("🎮 Creating matches...")
    matches = [
        {
            "_id": ObjectId(),
            "game_id": "fc25",
            "game_mode": "Ultimate Team",
            "bet_amount": 50.0,
            "platform_fee": 5.0,
            "creator_id": str(player1_id),
            "opponent_id": str(player2_id),
            "status": "completed",
            "winner_id": str(player1_id),
            "creator_submitted": True,
            "opponent_submitted": True,
            "creator_result": "win",
            "opponent_result": "loss",
            "created_at": datetime.utcnow() - timedelta(days=5),
            "completed_at": datetime.utcnow() - timedelta(days=5, hours=2)
        },
        {
            "_id": ObjectId(),
            "game_id": "fc25",
            "game_mode": "Pro Clubs",
            "bet_amount": 25.0,
            "platform_fee": 2.5,
            "creator_id": str(player2_id),
            "opponent_id": str(player3_id),
            "status": "in_progress",
            "created_at": datetime.utcnow() - timedelta(hours=3)
        },
        {
            "_id": ObjectId(),
            "game_id": "cod_mw3",
            "game_mode": "Search & Destroy",
            "bet_amount": 100.0,
            "platform_fee": 10.0,
            "creator_id": str(player1_id),
            "status": "open",
            "created_at": datetime.utcnow() - timedelta(hours=1)
        },
        {
            "_id": ObjectId(),
            "game_id": "fc25",
            "game_mode": "Ultimate Team",
            "bet_amount": 75.0,
            "platform_fee": 7.5,
            "creator_id": str(player3_id),
            "opponent_id": str(player1_id),
            "status": "disputed",
            "creator_submitted": True,
            "opponent_submitted": True,
            "creator_result": "win",
            "opponent_result": "win",
            "created_at": datetime.utcnow() - timedelta(days=2),
            "result_submitted_at": datetime.utcnow() - timedelta(days=2, hours=1)
        }
    ]

    await db.matches.insert_many(matches)
    print(f"✅ Created {len(matches)} matches")

    # Create a dispute for the disputed match
    print("⚖️  Creating disputes...")
    disputed_match_id = matches[3]["_id"]

    disputes = [
        {
            "_id": ObjectId(),
            "match_id": str(disputed_match_id),
            "creator_id": str(player3_id),
            "opponent_id": str(player1_id),
            "creator_claim": "win",
            "opponent_claim": "win",
            "status": "pending",
            "evidence_deadline": datetime.utcnow() + timedelta(hours=23),
            "created_at": datetime.utcnow() - timedelta(hours=1)
        }
    ]

    await db.disputes.insert_many(disputes)
    print(f"✅ Created {len(disputes)} disputes")

    # Create tournaments
    print("🏆 Creating tournaments...")
    tournaments = [
        {
            "_id": ObjectId(),
            "name": "FC25 Weekend Championship",
            "game_id": "fc25",
            "game_mode": "Ultimate Team",
            "entry_fee": 20.0,
            "prize_pool": 0.0,
            "max_participants": 8,
            "participants": [str(player1_id), str(player2_id), str(player3_id)],
            "status": "registration",
            "creator_id": str(admin_id),
            "created_at": datetime.utcnow() - timedelta(days=1)
        },
        {
            "_id": ObjectId(),
            "name": "COD MW3 Pro Tournament",
            "game_id": "cod_mw3",
            "game_mode": "Search & Destroy",
            "entry_fee": 50.0,
            "prize_pool": 200.0,
            "max_participants": 16,
            "participants": [str(player1_id), str(player2_id)],
            "status": "registration",
            "creator_id": str(admin_id),
            "created_at": datetime.utcnow() - timedelta(hours=12)
        }
    ]

    await db.tournaments.insert_many(tournaments)
    print(f"✅ Created {len(tournaments)} tournaments")

    # Create chat messages
    print("💬 Creating chat messages...")
    match_id = str(matches[1]["_id"])

    chat_messages = [
        {
            "_id": ObjectId(),
            "match_id": match_id,
            "user_id": str(player2_id),
            "username": "ElitePlayer",
            "message": "Good luck!",
            "timestamp": datetime.utcnow() - timedelta(hours=2, minutes=50)
        },
        {
            "_id": ObjectId(),
            "match_id": match_id,
            "user_id": str(player3_id),
            "username": "CasualGamer",
            "message": "You too! Let's have a good game",
            "timestamp": datetime.utcnow() - timedelta(hours=2, minutes=45)
        },
        {
            "_id": ObjectId(),
            "match_id": match_id,
            "user_id": str(player2_id),
            "username": "ElitePlayer",
            "message": "GG!",
            "timestamp": datetime.utcnow() - timedelta(minutes=30)
        }
    ]

    await db.chat_messages.insert_many(chat_messages)
    print(f"✅ Created {len(chat_messages)} chat messages")

    # Create wallet transactions
    print("💰 Creating wallet transactions...")
    transactions = [
        {
            "_id": ObjectId(),
            "user_id": str(player1_id),
            "type": "deposit",
            "amount": 100.0,
            "payment_method": "card",
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(days=10)
        },
        {
            "_id": ObjectId(),
            "user_id": str(player1_id),
            "type": "win",
            "amount": 95.0,
            "match_id": str(matches[0]["_id"]),
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(days=5)
        },
        {
            "_id": ObjectId(),
            "user_id": str(player2_id),
            "type": "deposit",
            "amount": 50.0,
            "payment_method": "crypto",
            "crypto_currency": "USDT_TRC20",
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(days=7)
        },
        {
            "_id": ObjectId(),
            "user_id": str(player2_id),
            "type": "loss",
            "amount": -50.0,
            "match_id": str(matches[0]["_id"]),
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(days=5)
        },
        {
            "_id": ObjectId(),
            "user_id": str(player3_id),
            "type": "deposit",
            "amount": 25.0,
            "payment_method": "card",
            "status": "completed",
            "created_at": datetime.utcnow() - timedelta(days=3)
        }
    ]

    await db.wallet_transactions.insert_many(transactions)
    print(f"✅ Created {len(transactions)} wallet transactions")

    # Create platform earnings
    print("📊 Creating platform earnings...")
    earnings = [
        {
            "_id": ObjectId(),
            "match_id": str(matches[0]["_id"]),
            "amount": 5.0,
            "created_at": datetime.utcnow() - timedelta(days=5)
        }
    ]

    await db.platform_earnings.insert_many(earnings)
    print(f"✅ Created {len(earnings)} platform earnings records")

    print("\n✨ Database seeding completed successfully!")
    print("\n📋 Summary:")
    print(f"   - {len(users)} users (admin, support, 3 players)")
    print(f"   - {len(matches)} matches (completed, in_progress, open, disputed)")
    print(f"   - {len(disputes)} disputes")
    print(f"   - {len(tournaments)} tournaments")
    print(f"   - {len(chat_messages)} chat messages")
    print(f"   - {len(transactions)} wallet transactions")
    print(f"   - {len(earnings)} platform earnings")
    print("\n🔑 Test Credentials:")
    print("   Admin:   admin@psbet.com / password123")
    print("   Support: support@psbet.com / password123")
    print("   Player1: player1@example.com / password123")
    print("   Player2: player2@example.com / password123")
    print("   Player3: player3@example.com / password123")

    client.close()

if __name__ == "__main__":
    asyncio.run(seed_database())

