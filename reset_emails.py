# reset_emails.py
from database.connection import get_db, init_db
from database.models import Email
from services.queue_manager import RedisQueueManager
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def reset_all():
    """Delete all emails and clear Redis queue"""
    init_db()
    
    # Clear Redis queue
    queue_manager = RedisQueueManager()
    if queue_manager.health_check():
        queue_manager.clear_queue()
        logger.info(" Redis queue cleared")
    
    # Delete all emails from database
    with get_db() as db:
        count = db.query(Email).delete()
        db.commit()
        logger.info(f" Deleted {count} emails from database")
    
    logger.info("🔄 Ready to start fresh! Run: python main.py")

if __name__ == "__main__":
    confirm = input("⚠️  This will delete all emails. Type 'yes' to confirm: ")
    if confirm.lower() == 'yes':
        reset_all()
    else:
        print("Cancelled.")