"""
Database Connection and Management
Singleton pattern for MongoDB connection
"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Singleton database manager for MongoDB"""
    
    _instance: Optional['DatabaseManager'] = None
    _client: Optional[AsyncIOMotorClient] = None
    _db: Optional[AsyncIOMotorDatabase] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def connect(self) -> None:
        """Establish database connection"""
        if self._client is None:
            logger.info(f"Connecting to MongoDB: {settings.MONGO_URL}")
            self._client = AsyncIOMotorClient(settings.MONGO_URL)
            self._db = self._client[settings.DB_NAME]
            logger.info(f"Connected to database: {settings.DB_NAME}")
    
    def close(self) -> None:
        """Close database connection"""
        if self._client:
            self._client.close()
            logger.info("Database connection closed")
            self._client = None
            self._db = None
    
    @property
    def db(self) -> AsyncIOMotorDatabase:
        """Get database instance"""
        if self._db is None:
            self.connect()
        return self._db
    
    @property
    def client(self) -> AsyncIOMotorClient:
        """Get client instance"""
        if self._client is None:
            self.connect()
        return self._client


# Global database instance
db_manager = DatabaseManager()


def get_database() -> AsyncIOMotorDatabase:
    """Dependency injection for database"""
    return db_manager.db

