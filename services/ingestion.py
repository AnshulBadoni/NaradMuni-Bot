# services/ingestion.py
from datetime import datetime
from typing import Set
from database.connection import get_db
from database.models import Email, EmailStatus
from services.email_client import GmailClient
from services.queue_manager import RedisQueueManager
from sqlalchemy.exc import IntegrityError
import logging

logger = logging.getLogger(__name__)

class IngestionService:
    def __init__(self):
        self.email_client = GmailClient()
        self.queue_manager = RedisQueueManager()
        self._processed_ids: Set[str] = set()
        
        # Test Redis connection
        if not self.queue_manager.health_check():
            raise ConnectionError("Redis connection failed!")
        
        logger.info(" Redis connected successfully")
        
        # Load processed IDs
        self._load_processed_ids()
        
        # Requeue stuck emails only once at startup
        self._requeue_stuck_emails()
    
    def _load_processed_ids(self):
        """Load already processed message IDs from database"""
        try:
            with get_db() as db:
                # Load ALL emails in database (any status)
                all_emails = db.query(Email.message_id, Email.status).all()
                
                # Track all known emails
                self._all_known_ids = {e.message_id for e in all_emails}
                
                # Only DONE or SKIPPED are fully processed
                self._processed_ids = {
                    e.message_id for e in all_emails 
                    if e.status in [EmailStatus.DONE, EmailStatus.SKIPPED]
                }
                
            logger.info(f"Loaded {len(self._processed_ids)} processed, {len(self._all_known_ids)} total known")
        except Exception as e:
            logger.error(f"Failed to load processed IDs: {e}")
            self._processed_ids = set()
            self._all_known_ids = set()
    
    def _requeue_stuck_emails(self):
        """Requeue emails stuck in RECEIVED status - only at startup"""
        try:
            with get_db() as db:
                stuck = db.query(Email).filter(
                    Email.status == EmailStatus.RECEIVED
                ).all()
                
                if not stuck:
                    logger.info("No stuck emails to requeue")
                    return
                
                logger.info(f"Found {len(stuck)} stuck emails, requeuing...")
                
                for email in stuck:
                    self.queue_manager.enqueue(email.message_id, {
                        'subject': email.subject,
                        'from': email.sender
                    })
                
                logger.info(f" Requeued {len(stuck)} emails")
                
        except Exception as e:
            logger.error(f"Failed to requeue stuck emails: {e}")
    
    def fetch_and_queue_emails(self, max_emails: int = 20) -> int:
        """Fetch new emails and add to processing queue"""
        queued_count = 0
        
        try:
            messages = self.email_client.get_unread_messages(max_emails)
            logger.info(f"Found {len(messages)} unread messages")
            
            for msg in messages:
                message_id = msg['id']
                
                # Skip if already in database (any status)
                if message_id in self._all_known_ids:
                    continue
                
                # Get message details
                details = self.email_client.get_message_details(message_id)
                if not details:
                    continue
                
                # Save to database
                if self._save_email(details):
                    # Add to known IDs
                    self._all_known_ids.add(message_id)
                    
                    # Enqueue for processing
                    if self.queue_manager.enqueue(message_id, {
                        'subject': details.get('subject'),
                        'from': details.get('from')
                    }):
                        queued_count += 1
            
            if queued_count > 0:
                logger.info(f"Queued {queued_count} NEW emails for processing")
            else:
                logger.info("No new emails to queue")
                
            logger.info(f"📊 Current queue length: {self.queue_manager.queue_length()}")
            return queued_count
            
        except Exception as e:
            logger.error(f"Error in fetch_and_queue_emails: {e}")
            return 0
    
    def _save_email(self, details: dict) -> bool:
        """Save email metadata to database"""
        try:
            with get_db() as db:
                # Check if exists
                existing = db.query(Email).filter(
                    Email.message_id == details['id']
                ).first()
                
                if existing:
                    return False
                
                email = Email(
                    message_id=details['id'],
                    thread_id=details.get('thread_id'),
                    subject=details.get('subject'),
                    sender=details.get('from'),
                    snippet=details.get('snippet'),
                    status=EmailStatus.RECEIVED,
                    received_at=datetime.utcnow()
                )
                db.add(email)
                db.commit()
                logger.info(f"✉️ New email saved: {details.get('subject', '')[:50]}...")
            return True
        except IntegrityError:
            return False
        except Exception as e:
            logger.error(f"Failed to save email: {e}")
            return False