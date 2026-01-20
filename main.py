import schedule
import time
import logging
from database.connection import init_db
from services.ingestion import IngestionService
from config import settings

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    # Initialize database
    init_db()
    logger.info("Database initialized")
    
    # Create ingestion service
    ingestion = IngestionService()
    
    # Schedule email checks
    def check_emails():
        try:
            count = ingestion.fetch_and_queue_emails()
            logger.info(f"Checked emails, queued {count} new messages")
        except Exception as e:
            logger.error(f"Error checking emails: {e}")
    
    # Run immediately on start
    check_emails()
    
    # Schedule periodic checks
    schedule.every(settings.EMAIL_POLL_INTERVAL).seconds.do(check_emails)
    
    logger.info(f"Ingestion service started (polling every {settings.EMAIL_POLL_INTERVAL}s)")
    
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == "__main__":
    main()