import os
import time
import psycopg2
from datetime import datetime

def get_db_connection():
    """Create and return a database connection."""
    return psycopg2.connect(
        host=os.environ.get('PGHOST'),
        database=os.environ.get('PGDATABASE'),
        user=os.environ.get('PGUSER'),
        password=os.environ.get('PGPASSWORD'),
        port=os.environ.get('PGPORT')
    )

def cleanup_expired_consents():
    """Run cleanup job for expired consents."""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute('SELECT * FROM cleanup_expired_consents()')
        results = cur.fetchall()
        conn.commit()
        print(f"[{datetime.now()}] Cleaned up {len(results)} expired consents")
        cur.close()
        return len(results)
    except Exception as e:
        print(f"[{datetime.now()}] Error cleaning up expired consents: {e}")
        conn.rollback()
        return 0
    finally:
        conn.close()

def queue_expiry_notifications():
    """Queue email notifications for expiring consents."""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute('SELECT * FROM queue_expiry_notifications_batch(7)')
        results = cur.fetchall()
        conn.commit()
        print(f"[{datetime.now()}] Queued {len(results)} expiry notifications")
        cur.close()
        return len(results)
    except Exception as e:
        print(f"[{datetime.now()}] Error queuing notifications: {e}")
        conn.rollback()
        return 0
    finally:
        conn.close()

def cleanup_old_logs():
    """Clean up old audit and activity logs."""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        cur.execute('SELECT cleanup_old_audit_logs(90)')
        audit_count = cur.fetchone()[0]
        
        cur.execute('SELECT cleanup_old_activity_logs(90)')
        activity_count = cur.fetchone()[0]
        
        conn.commit()
        print(f"[{datetime.now()}] Cleaned up {audit_count} audit logs and {activity_count} activity logs")
        cur.close()
        return audit_count + activity_count
    except Exception as e:
        print(f"[{datetime.now()}] Error cleaning up logs: {e}")
        conn.rollback()
        return 0
    finally:
        conn.close()

def run_scheduled_jobs():
    """Run all scheduled maintenance jobs."""
    print(f"\n{'='*60}")
    print(f"Running scheduled jobs at {datetime.now()}")
    print(f"{'='*60}\n")
    
    cleanup_expired_consents()
    queue_expiry_notifications()
    cleanup_old_logs()
    
    print(f"\n{'='*60}")
    print(f"Scheduled jobs completed at {datetime.now()}")
    print(f"{'='*60}\n")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        job = sys.argv[1]
        if job == 'cleanup':
            cleanup_expired_consents()
        elif job == 'notify':
            queue_expiry_notifications()
        elif job == 'logs':
            cleanup_old_logs()
        else:
            print(f"Unknown job: {job}")
            print("Available jobs: cleanup, notify, logs")
    else:
        print("ConsentChain Scheduler")
        print("=" * 60)
        print("Run individual jobs:")
        print("  python scheduler.py cleanup   - Cleanup expired consents")
        print("  python scheduler.py notify    - Queue expiry notifications")
        print("  python scheduler.py logs      - Cleanup old logs")
        print("\nOr run all jobs:")
        print("  python scheduler.py all")
        print("=" * 60)
        
        if input("\nRun all jobs now? (y/n): ").lower() == 'y':
            run_scheduled_jobs()
