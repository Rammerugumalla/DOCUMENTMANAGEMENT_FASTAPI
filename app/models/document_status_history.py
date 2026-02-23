from sqlalchemy import Column, String, ForeignKey, DateTime
from app.database import Base
from datetime import datetime
import uuid


class DocumentStatusHistory(Base):
    __tablename__ = "document_status_history"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String, ForeignKey("documents.id"))
    old_status = Column(String)
    new_status = Column(String)
    changed_by = Column(String, ForeignKey("users.id"))
    changed_at = Column(DateTime, default=datetime.utcnow)
