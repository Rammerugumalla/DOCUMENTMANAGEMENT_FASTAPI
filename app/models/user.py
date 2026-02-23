from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from app.database import Base
import uuid


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user")  # admin or user

    # Relationship with Document model
    documents = relationship(
        "Document",
        backref="owner",
        cascade="all, delete-orphan"
    )
