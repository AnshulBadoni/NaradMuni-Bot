# clear_queue.py
from services.queue_manager import RedisQueueManager

qm = RedisQueueManager()
print(f"Current queue length: {qm.queue_length()}")
qm.clear_queue()
print(" Queue cleared!")
print(f"New queue length: {qm.queue_length()}")