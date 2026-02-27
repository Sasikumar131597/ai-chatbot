# database/db_manager.py
from typing import List, Optional, Type, TypeVar

from sqlmodel import Session as SQLSession
from sqlmodel import SQLModel, create_engine, select

from config import DATABASE_URL

# Create engine
engine = create_engine(DATABASE_URL, echo=False)

# Generic type for models
T = TypeVar("T", bound=SQLModel)


class DatabaseManager:
    """Database manager using SQLModel ORM"""

    @staticmethod
    def create_tables():
        """Create all tables defined in models"""
        from models import (
            AgentLog,
            Inventory,
            Order,
            OrderItem,
            Product,
            Session,
            Transaction,
            User,
        )

        SQLModel.metadata.create_all(engine)
        print("✅ All tables created successfully!")

    @staticmethod
    def get_session() -> SQLSession:
        """Get database session"""
        return SQLSession(engine)

    @staticmethod
    def add(obj: SQLModel) -> SQLModel:
        """Add single object"""
        with SQLSession(engine) as session:
            session.add(obj)
            session.commit()
            session.refresh(obj)
            return obj

    @staticmethod
    def add_all(objects: List[SQLModel]):
        """Add multiple objects"""
        with SQLSession(engine) as session:
            session.add_all(objects)
            session.commit()

    @staticmethod
    def get_by_id(model: Type[T], id: str) -> Optional[T]:
        """Get single record by ID"""
        with SQLSession(engine) as session:
            return session.get(model, id)

    @staticmethod
    def get_all(model: Type[T]) -> List[T]:
        """Get all records of a model"""
        with SQLSession(engine) as session:
            statement = select(model)
            results = session.exec(statement)
            return results.all()

    @staticmethod
    def query(statement):
        """Execute custom query"""
        with SQLSession(engine) as session:
            results = session.exec(statement)
            return results.all()

    @staticmethod
    def update(obj: SQLModel) -> SQLModel:
        """Update existing object"""
        with SQLSession(engine) as session:
            session.add(obj)
            session.commit()
            session.refresh(obj)
            return obj

    @staticmethod
    def delete(obj: SQLModel):
        """Delete object"""
        with SQLSession(engine) as session:
            session.delete(obj)
            session.commit()


# Singleton instance
db = DatabaseManager()
