import os
import psycopg2

def setup_database():
    """Execute the database setup SQL script."""
    try:
        conn = psycopg2.connect(
            host=os.environ.get('PGHOST'),
            database=os.environ.get('PGDATABASE'),
            user=os.environ.get('PGUSER'),
            password=os.environ.get('PGPASSWORD'),
            port=os.environ.get('PGPORT')
        )
        
        cur = conn.cursor()
        
        with open('db_setup.sql', 'r') as f:
            sql_script = f.read()
        
        cur.execute(sql_script)
        conn.commit()
        
        print("✓ Database setup completed successfully!")
        print("✓ Tables created: users, consents, audit_log")
        print("✓ Stored procedures created: add_user, add_consent, revoke_consent, get_active_consents, get_expiring_consents")
        print("✓ Trigger created: consent_audit_trigger")
        print("✓ Views created: dashboard_active_consents, dashboard_expiring_consents")
        print("✓ Example data inserted")
        
        cur.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"✗ Database setup failed: {e}")
        return False

if __name__ == '__main__':
    setup_database()
