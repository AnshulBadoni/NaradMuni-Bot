# workers/email_worker.py
import logging
import time
from datetime import datetime
from database.connection import get_db
from database.models import Email, EmailStatus
from services.queue_manager import RedisQueueManager
from services.email_client import GmailClient
# Update import: Import the function directly
from services.classifier import is_job_related, classify_with_llm
from services.telegram_notifier import TelegramNotifier

logger = logging.getLogger(__name__)

class EmailWorker:
    def __init__(self):
        self.queue_manager = RedisQueueManager()
        self.email_client = GmailClient()
        self.notifier = TelegramNotifier()
        self.running = False
    
    def start(self):
        """Start the worker loop"""
        self.running = True
        logger.info("Email worker started")
        
        while self.running:
            try:
                # Blocking pop with 5 second timeout
                item = self.queue_manager.dequeue(timeout=5)
                
                if item:
                    self.process_email(item)
                    
            except KeyboardInterrupt:
                self.stop()
            except Exception as e:
                logger.error(f"Worker error: {e}")
                time.sleep(5)  # Back off on error
    
    def stop(self):
        """Stop the worker"""
        self.running = False
        logger.info("Email worker stopped")
    
    def process_email(self, queue_item: dict):
        """Process a single email from the queue"""
        message_id = queue_item.get('message_id')
        logger.info(f"Processing email: {message_id}")
        
        try:
            # Update status to PROCESSING
            self._update_status(message_id, EmailStatus.PROCESSING)
            
            # Get full email details
            details = self.email_client.get_message_details(message_id)
            if not details:
                raise Exception("Failed to fetch email details")
            
            # Use the new hybrid classifier function
            is_job = is_job_related(
                subject=details.get('subject', ''),
                body=details.get('body', ''),
                sender=details.get('from', '')
            )
            
            # If job-related, determine specific label for notification (HR vs JOB)
            classification = "OTHER"
            if is_job:
                # Simple logic to distinguish HR vs JOB for the label
                # Since is_job_related returns bool, we can do a quick check or just call it JOB
                # Or use the fast classifier again to get a label
                from services.classifier import fast_classifier
                label, _ = fast_classifier.classify(
                    details.get('subject', ''),
                    details.get('body', ''),
                    details.get('from', '')
                )
                classification = "HR" if label == "HR" else "JOB"
                
                # Update DB classification
                self._update_classification(message_id, classification)
                
                # Send notification
                details['classification'] = classification
                if self.notifier.send_notification_sync(details):
                    self._update_status(message_id, EmailStatus.DONE)
                    logger.info(f"Email {message_id} classified as {classification}, notification sent")
                else:
                    self._update_status(message_id, EmailStatus.FAILED, "Notification failed")
            else:
                self._update_classification(message_id, "OTHER")
                self._update_status(message_id, EmailStatus.SKIPPED)
                logger.info(f"Email {message_id} classified as OTHER, skipped")
                
        except Exception as e:
            logger.error(f"Failed to process {message_id}: {e}")
            self._update_status(message_id, EmailStatus.FAILED, str(e))
    
    def _update_status(self, message_id: str, status: EmailStatus, error: str = None):
        """Update email status in database"""
        with get_db() as db:
            email = db.query(Email).filter(Email.message_id == message_id).first()
            if email:
                email.status = status
                email.processed_at = datetime.utcnow()
                if error:
                    email.error_message = error
    
    def _update_classification(self, message_id: str, classification: str):
        """Update email classification in database"""
        with get_db() as db:
            email = db.query(Email).filter(Email.message_id == message_id).first()
            if email:
                email.classification = classification