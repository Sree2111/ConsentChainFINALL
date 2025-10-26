import os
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

def send_email_with_sendgrid(recipient, subject, body):
    """
    Send email using SendGrid.
    To use this function:
    1. Set up the SendGrid connector in Replit
    2. Or set the SENDGRID_API_KEY environment secret
    3. Install sendgrid package: pip install sendgrid
    """
    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail
        
        api_key = os.environ.get('SENDGRID_API_KEY')
        if not api_key:
            print("⚠️  SENDGRID_API_KEY not set. Email not sent.")
            return False
        
        message = Mail(
            from_email='noreply@consentchain.com',
            to_emails=recipient,
            subject=subject,
            html_content=body
        )
        
        sg = SendGridAPIClient(api_key)
        response = sg.send(message)
        
        print(f"✅ Email sent to {recipient}: {subject}")
        return True
        
    except ImportError:
        print("⚠️  SendGrid not installed. Run: pip install sendgrid")
        return False
    except Exception as e:
        print(f"❌ Error sending email: {e}")
        return False

def process_email_queue(limit=10):
    """
    Process pending emails from the email queue.
    Returns the number of emails sent.
    """
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Get pending emails
        cur.execute('SELECT * FROM get_pending_emails(%s)', (limit,))
        pending_emails = cur.fetchall()
        
        sent_count = 0
        failed_count = 0
        
        for email in pending_emails:
            email_id = email[0]
            recipient = email[1]
            subject = email[2]
            body = email[3]
            
            # Try to send the email
            success = send_email_with_sendgrid(recipient, subject, body)
            
            if success:
                cur.execute('SELECT mark_email_sent(%s)', (email_id,))
                sent_count += 1
            else:
                cur.execute('SELECT mark_email_failed(%s, %s)', 
                          (email_id, 'SendGrid API error'))
                failed_count += 1
            
            conn.commit()
        
        print(f"\n📧 Email Processing Summary:")
        print(f"  ✅ Sent: {sent_count}")
        print(f"  ❌ Failed: {failed_count}")
        print(f"  📋 Total processed: {len(pending_emails)}")
        
        cur.close()
        return sent_count
        
    except Exception as e:
        print(f"❌ Error processing email queue: {e}")
        conn.rollback()
        return 0
    finally:
        conn.close()

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'process':
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        process_email_queue(limit)
    else:
        print("Email Sender for ConsentChain")
        print("=" * 60)
        print("Usage:")
        print("  python email_sender.py process [limit]")
        print("\nSetup:")
        print("  1. Set up SendGrid connector in Replit, OR")
        print("  2. Add SENDGRID_API_KEY to secrets")
        print("  3. Install: pip install sendgrid")
        print("=" * 60)
