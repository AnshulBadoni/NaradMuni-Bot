# database/models.py
from sqlalchemy import Column, String, DateTime, Text, Enum as SQLEnum
from sqlalchemy.orm import declarative_base
from datetime import datetime
import enum

Base = declarative_base()

class EmailStatus(enum.Enum):
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    DONE = "DONE"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"

class Email(Base):
    __tablename__ = "emails"
    
    # MySQL: Use VARCHAR with specific length for primary key
    message_id = Column(String(255), primary_key=True)
    thread_id = Column(String(255), nullable=True)
    subject = Column(Text, nullable=True)
    sender = Column(String(500), nullable=True)  # Emails can be long
    snippet = Column(Text, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    status = Column(SQLEnum(EmailStatus), default=EmailStatus.RECEIVED)
    classification = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<Email(id={self.message_id}, status={self.status})>"