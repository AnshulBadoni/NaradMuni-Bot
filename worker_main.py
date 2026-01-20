# worker_main.py - Processing Worker
import logging
from database.connection import init_db
from workers.email_worker import EmailWorker

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    # Initialize database
    init_db()
    logger.info("Database initialized")
    
    # Start worker
    worker = EmailWorker()
    
    try:
        worker.start()
    except KeyboardInterrupt:
        worker.stop()
        logger.info("Worker shutdown complete")

if __name__ == "__main__":
    main()