import redis
import json
from typing import Optional, Dict, List
from config import settings
import logging

logger = logging.getLogger(__name__)

class RedisQueueManager:
    def __init__(self):
        # Aiven Redis requires SSL
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
            ssl=settings.REDIS_SSL,
            ssl_cert_reqs=None,  # Or provide cert path
            decode_responses=True
        )
        self.queue_name = settings.REDIS_QUEUE_NAME
        
    def health_check(self) -> bool:
        """Check Redis connection"""
        try:
            return self.redis_client.ping()
        except redis.ConnectionError as e:
            logger.error(f"Redis connection failed: {e}")
            return False
    
    def enqueue(self, message_id: str, metadata: Dict = None) -> bool:
        """Add message to queue"""
        try:
            payload = json.dumps({
                'message_id': message_id,
                'metadata': metadata or {}
            })
            self.redis_client.lpush(self.queue_name, payload)
            logger.info(f"Enqueued message: {message_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to enqueue {message_id}: {e}")
            return False
    
    def dequeue(self, timeout: int = 0) -> Optional[Dict]:
        """Pop message from queue (blocking)"""
        try:
            result = self.redis_client.brpop(self.queue_name, timeout=timeout)
            if result:
                _, payload = result
                return json.loads(payload)
            return None
        except Exception as e:
            logger.error(f"Failed to dequeue: {e}")
            return None
    
    def dequeue_batch(self, batch_size: int = 10) -> List[Dict]:
        """Pop multiple messages from queue"""
        messages = []
        for _ in range(batch_size):
            result = self.redis_client.rpop(self.queue_name)
            if result:
                messages.append(json.loads(result))
            else:
                break
        return messages
    
    def queue_length(self) -> int:
        """Get current queue length"""
        return self.redis_client.llen(self.queue_name)
    
    def clear_queue(self):
        """Clear all messages from queue"""
        self.redis_client.delete(self.queue_name)