# status.py
from database.connection import get_db, init_db
from database.models import Email, EmailStatus
from services.queue_manager import RedisQueueManager
from sqlalchemy import func

init_db()

print("\n📊 EMAIL NOTIFIER STATUS\n" + "="*40)

# Database status
with get_db() as db:
    total = db.query(Email).count()
    received = db.query(Email).filter(Email.status == EmailStatus.RECEIVED).count()
    processing = db.query(Email).filter(Email.status == EmailStatus.PROCESSING).count()
    done = db.query(Email).filter(Email.status == EmailStatus.DONE).count()
    skipped = db.query(Email).filter(Email.status == EmailStatus.SKIPPED).count()
    failed = db.query(Email).filter(Email.status == EmailStatus.FAILED).count()

print(f"\n📧 Database Emails:")
print(f"   Total:      {total}")
print(f"   Received:   {received} (waiting)")
print(f"   Processing: {processing}")
print(f"   Done:       {done} (notified)")
print(f"   Skipped:    {skipped} (not job-related)")
print(f"   Failed:     {failed}")

# Redis status
try:
    qm = RedisQueueManager()
    if qm.health_check():
        print(f"\n📮 Redis Queue:")
        print(f"   Queue length: {qm.queue_length()}")
        print(f"   Status:  Connected")
    else:
        print(f"\n📮 Redis Queue: ❌ Connection failed")
except Exception as e:
    print(f"\n📮 Redis Queue: ❌ Error - {e}")

print("\n" + "="*40)