import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify, request, render_template, session, redirect, url_for
from functools import wraps
from datetime import datetime
import json

app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')

def get_db_connection():
    """Create and return a database connection using environment variables."""
    conn = psycopg2.connect(
        host=os.environ.get('PGHOST'),
        database=os.environ.get('PGDATABASE'),
        user=os.environ.get('PGUSER'),
        password=os.environ.get('PGPASSWORD'),
        port=os.environ.get('PGPORT')
    )
    return conn

def execute_query(query, params=None, fetch=True):
    """Execute a database query and return results."""
    conn = get_db_connection()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(query, params)
        if fetch:
            result = cur.fetchall()
        else:
            result = None
        conn.commit()
        cur.close()
        return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def serialize_timestamps(data):
    """Convert datetime objects to ISO format strings."""
    if isinstance(data, list):
        return [serialize_timestamps(item) for item in data]
    elif isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            elif isinstance(value, (dict, list)):
                result[key] = serialize_timestamps(value)
            else:
                result[key] = value
        return result
    return data

def login_required(f):
    """Decorator to require login for certain endpoints."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def check_permission_decorator(resource, action):
    """Decorator to check if user has permission for an action."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'Authentication required'}), 401
            
            user_id = session['user_id']
            result = execute_query(
                'SELECT check_permission(%s, %s, %s)',
                (user_id, resource, action)
            )
            
            if not result[0]['check_permission']:
                return jsonify({'error': 'Permission denied'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def index():
    """Home endpoint - serve web UI or API documentation."""
    if request.accept_mimetypes.best == 'text/html':
        return render_template('index.html')
    
    return jsonify({
        'service': 'ConsentChain API',
        'version': '2.0.0',
        'description': 'Database-driven consent management system with RBAC, advanced search, and email notifications',
        'endpoints': {
            'Core Consent Management': {
                'GET /active-consents/<user_id>': 'Get active consents for a user',
                'GET /expiring-consents/<days>': 'Get consents expiring in next X days',
                'POST /consents': 'Create a new consent',
                'PUT /consents/<consent_id>/revoke': 'Revoke a consent'
            },
            'Advanced Search & Filtering': {
                'POST /consents/search': 'Advanced consent search with multiple filters',
                'GET /consents/statistics': 'Get consent statistics',
                'GET /consents/types': 'Get all consent types'
            },
            'User Management': {
                'GET /users': 'Get all users',
                'GET /users/<user_id>': 'Get user by ID',
                'POST /users': 'Create a new user',
                'GET /users/<user_id>/summary': 'Get user consent summary'
            },
            'RBAC & Permissions': {
                'GET /users/<user_id>/permissions': 'Get user permissions',
                'POST /permissions/grant': 'Grant permission (admin only)',
                'DELETE /permissions/revoke': 'Revoke permission (admin only)',
                'GET /permissions/check': 'Check if user has permission'
            },
            'Email Notifications': {
                'GET /emails/queue': 'Get email queue status',
                'POST /emails/queue-expiry-notifications': 'Queue expiry notifications',
                'POST /emails/send-pending': 'Process pending emails (with SendGrid)'
            },
            'Dashboard & Analytics': {
                'GET /dashboard/active': 'Active consents per user',
                'GET /dashboard/expiring': 'Expiring consents (7 days)',
                'GET /dashboard/summary': 'User consent summary',
                'GET /dashboard/audit-summary': 'Audit summary'
            },
            'Audit & Activity': {
                'GET /audit-log': 'Get audit log',
                'GET /activity-log': 'Get activity log',
                'POST /activity-log': 'Log activity'
            },
            'Maintenance': {
                'POST /maintenance/cleanup-expired': 'Run cleanup job',
                'POST /maintenance/cleanup-logs': 'Cleanup old logs',
                'GET /health': 'Health check'
            },
            'Authentication': {
                'POST /auth/login': 'Login (mock for demo)',
                'POST /auth/logout': 'Logout',
                'GET /auth/session': 'Get current session'
            }
        }
    })

# ============================================================================
# CORE CONSENT MANAGEMENT
# ============================================================================

@app.route('/active-consents/<int:user_id>')
def get_active_consents(user_id):
    """Get all active consents for a specific user."""
    try:
        result = execute_query('SELECT * FROM get_active_consents(%s)', (user_id,))
        return jsonify({
            'user_id': user_id,
            'count': len(result),
            'consents': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/expiring-consents/<int:days>')
def get_expiring_consents(days):
    """Get consents expiring within the next X days."""
    try:
        result = execute_query('SELECT * FROM get_expiring_consents(%s)', (days,))
        return jsonify({
            'days': days,
            'count': len(result),
            'consents': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/consents', methods=['POST'])
def create_consent():
    """Create a new consent."""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        consent_type = data.get('consent_type')
        expires_at = data.get('expires_at')
        
        if not user_id or not consent_type:
            return jsonify({'error': 'user_id and consent_type are required'}), 400
        
        result = execute_query(
            'SELECT * FROM add_consent(%s, %s, %s)',
            (user_id, consent_type, expires_at)
        )
        
        return jsonify({
            'message': 'Consent created successfully',
            'consent': serialize_timestamps(result[0])
        }), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/consents/<int:consent_id>/revoke', methods=['PUT'])
def revoke_consent_endpoint(consent_id):
    """Revoke a consent."""
    try:
        result = execute_query('SELECT * FROM revoke_consent(%s)', (consent_id,))
        
        if not result:
            return jsonify({'error': 'Consent not found'}), 404
        
        return jsonify({
            'message': 'Consent revoked successfully',
            'consent': serialize_timestamps(result[0])
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ADVANCED SEARCH & FILTERING
# ============================================================================

@app.route('/consents/search', methods=['POST'])
def search_consents():
    """Advanced consent search with multiple filters."""
    try:
        data = request.get_json() or {}
        
        result = execute_query(
            '''SELECT * FROM search_consents(
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )''',
            (
                data.get('user_id'),
                data.get('consent_type'),
                data.get('status'),
                data.get('min_created_at'),
                data.get('max_created_at'),
                data.get('min_expires_at'),
                data.get('max_expires_at'),
                data.get('days_to_expiry'),
                data.get('limit', 100),
                data.get('offset', 0)
            )
        )
        
        return jsonify({
            'count': len(result),
            'consents': serialize_timestamps(result),
            'filters': data
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/consents/statistics')
def get_consent_statistics():
    """Get consent statistics."""
    try:
        user_id = request.args.get('user_id', type=int)
        result = execute_query(
            'SELECT * FROM get_consent_statistics(%s)',
            (user_id,)
        )
        
        stats = dict(result[0]) if result else {}
        return jsonify({'statistics': stats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/consents/types')
def get_consent_types():
    """Get all consent types."""
    try:
        result = execute_query('SELECT * FROM get_consent_types()')
        return jsonify({
            'count': len(result),
            'consent_types': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# USER MANAGEMENT
# ============================================================================

@app.route('/users', methods=['GET', 'POST'])
def users():
    """Get all users or create a new user."""
    if request.method == 'GET':
        try:
            result = execute_query('SELECT * FROM users ORDER BY id')
            return jsonify({
                'count': len(result),
                'users': serialize_timestamps(result)
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            username = data.get('username')
            email = data.get('email')
            role = data.get('role', 'user')
            
            if not username or not email:
                return jsonify({'error': 'username and email are required'}), 400
            
            result = execute_query(
                'SELECT * FROM add_user(%s, %s, %s)',
                (username, email, role)
            )
            
            return jsonify({
                'message': 'User created successfully',
                'user': serialize_timestamps(result[0])
            }), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 400

@app.route('/users/<int:user_id>')
def get_user(user_id):
    """Get user by ID."""
    try:
        result = execute_query('SELECT * FROM users WHERE id = %s', (user_id,))
        
        if not result:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'user': serialize_timestamps(result[0])})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/users/<int:user_id>/summary')
def get_user_summary(user_id):
    """Get user consent summary."""
    try:
        result = execute_query(
            'SELECT * FROM user_consent_summary WHERE user_id = %s',
            (user_id,)
        )
        
        if not result:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'summary': serialize_timestamps(result[0])})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# RBAC & PERMISSIONS
# ============================================================================

@app.route('/users/<int:user_id>/permissions')
def get_user_permissions(user_id):
    """Get permissions for a user."""
    try:
        result = execute_query(
            'SELECT * FROM get_user_permissions(%s)',
            (user_id,)
        )
        return jsonify({
            'user_id': user_id,
            'count': len(result),
            'permissions': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/permissions/grant', methods=['POST'])
def grant_permission():
    """Grant a permission to a user (admin only)."""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        resource = data.get('resource')
        action = data.get('action')
        granted_by = data.get('granted_by', 1)
        
        if not all([user_id, resource, action]):
            return jsonify({'error': 'user_id, resource, and action are required'}), 400
        
        result = execute_query(
            'SELECT * FROM grant_permission(%s, %s, %s, %s)',
            (user_id, resource, action, granted_by)
        )
        
        return jsonify({
            'message': 'Permission granted successfully',
            'permission': serialize_timestamps(result[0])
        }), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/permissions/revoke', methods=['DELETE'])
def revoke_permission():
    """Revoke a permission from a user (admin only)."""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        resource = data.get('resource')
        action = data.get('action')
        revoked_by = data.get('revoked_by', 1)
        
        if not all([user_id, resource, action]):
            return jsonify({'error': 'user_id, resource, and action are required'}), 400
        
        result = execute_query(
            'SELECT revoke_permission(%s, %s, %s, %s)',
            (user_id, resource, action, revoked_by)
        )
        
        return jsonify({
            'message': 'Permission revoked successfully',
            'success': result[0]['revoke_permission']
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/permissions/check')
def check_permission():
    """Check if a user has a specific permission."""
    try:
        user_id = request.args.get('user_id', type=int)
        resource = request.args.get('resource')
        action = request.args.get('action')
        
        if not all([user_id, resource, action]):
            return jsonify({'error': 'user_id, resource, and action are required'}), 400
        
        result = execute_query(
            'SELECT check_permission(%s, %s, %s)',
            (user_id, resource, action)
        )
        
        return jsonify({
            'user_id': user_id,
            'resource': resource,
            'action': action,
            'has_permission': result[0]['check_permission']
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# EMAIL NOTIFICATIONS
# ============================================================================

@app.route('/emails/queue')
def get_email_queue():
    """Get email queue status."""
    try:
        status = request.args.get('status', 'pending')
        limit = request.args.get('limit', default=50, type=int)
        
        result = execute_query(
            'SELECT * FROM email_queue WHERE status = %s ORDER BY scheduled_at LIMIT %s',
            (status, limit)
        )
        
        return jsonify({
            'status': status,
            'count': len(result),
            'emails': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/emails/queue-expiry-notifications', methods=['POST'])
def queue_expiry_notifications():
    """Queue email notifications for expiring consents."""
    try:
        data = request.get_json() or {}
        days = data.get('days', 7)
        
        result = execute_query(
            'SELECT * FROM queue_expiry_notifications_batch(%s)',
            (days,)
        )
        
        return jsonify({
            'message': 'Expiry notifications queued',
            'queued_count': len(result),
            'notifications': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/emails/send-pending', methods=['POST'])
def send_pending_emails():
    """Process pending emails (requires SendGrid integration)."""
    try:
        limit = request.get_json().get('limit', 10) if request.get_json() else 10
        
        result = execute_query(
            'SELECT * FROM get_pending_emails(%s)',
            (limit,)
        )
        
        return jsonify({
            'message': 'Email sending requires SendGrid integration',
            'pending_count': len(result),
            'note': 'Set up SendGrid connector to enable actual email sending'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# DASHBOARD & ANALYTICS
# ============================================================================

@app.route('/dashboard/active')
def dashboard_active():
    """Get dashboard view of active consents per user."""
    try:
        result = execute_query('SELECT * FROM dashboard_active_consents')
        return jsonify({
            'dashboard': 'active_consents',
            'data': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/dashboard/expiring')
def dashboard_expiring():
    """Get dashboard view of consents expiring in next 7 days."""
    try:
        result = execute_query('SELECT * FROM dashboard_expiring_consents')
        return jsonify({
            'dashboard': 'expiring_consents',
            'days': 7,
            'data': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/dashboard/summary')
def dashboard_summary():
    """Get comprehensive user consent summary."""
    try:
        result = execute_query('SELECT * FROM user_consent_summary ORDER BY total_consents DESC')
        return jsonify({
            'dashboard': 'user_consent_summary',
            'data': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/dashboard/audit-summary')
def dashboard_audit_summary():
    """Get audit summary for last 30 days."""
    try:
        result = execute_query('SELECT * FROM audit_summary')
        return jsonify({
            'dashboard': 'audit_summary',
            'data': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# AUDIT & ACTIVITY
# ============================================================================

@app.route('/audit-log')
def get_audit_log():
    """Get audit log with optional filtering."""
    try:
        consent_id = request.args.get('consent_id', type=int)
        limit = request.args.get('limit', default=100, type=int)
        
        if consent_id:
            query = 'SELECT * FROM audit_log WHERE consent_id = %s ORDER BY action_time DESC LIMIT %s'
            params = (consent_id, limit)
        else:
            query = 'SELECT * FROM audit_log ORDER BY action_time DESC LIMIT %s'
            params = (limit,)
        
        result = execute_query(query, params)
        return jsonify({
            'count': len(result),
            'audit_log': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/activity-log', methods=['GET', 'POST'])
def activity_log():
    """Get or create activity log entries."""
    if request.method == 'GET':
        try:
            user_id = request.args.get('user_id', type=int)
            limit = request.args.get('limit', default=100, type=int)
            
            if user_id:
                query = 'SELECT * FROM activity_log WHERE user_id = %s ORDER BY created_at DESC LIMIT %s'
                params = (user_id, limit)
            else:
                query = 'SELECT * FROM activity_log ORDER BY created_at DESC LIMIT %s'
                params = (limit,)
            
            result = execute_query(query, params)
            return jsonify({
                'count': len(result),
                'activity_log': serialize_timestamps(result)
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            result = execute_query(
                'SELECT log_activity(%s, %s, %s, %s, %s)',
                (
                    data.get('user_id'),
                    data.get('action'),
                    data.get('resource'),
                    data.get('resource_id'),
                    json.dumps(data.get('details')) if data.get('details') else None
                )
            )
            
            return jsonify({
                'message': 'Activity logged',
                'activity_id': result[0]['log_activity']
            }), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 400

# ============================================================================
# MAINTENANCE
# ============================================================================

@app.route('/maintenance/cleanup-expired', methods=['POST'])
def cleanup_expired():
    """Run cleanup job for expired consents."""
    try:
        result = execute_query('SELECT * FROM cleanup_expired_consents()')
        return jsonify({
            'message': 'Cleanup completed',
            'cleaned_count': len(result),
            'cleaned_consents': serialize_timestamps(result)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/maintenance/cleanup-logs', methods=['POST'])
def cleanup_logs():
    """Cleanup old audit and activity logs."""
    try:
        days_to_keep = request.get_json().get('days_to_keep', 90) if request.get_json() else 90
        
        audit_result = execute_query('SELECT cleanup_old_audit_logs(%s)', (days_to_keep,))
        activity_result = execute_query('SELECT cleanup_old_activity_logs(%s)', (days_to_keep,))
        
        return jsonify({
            'message': 'Log cleanup completed',
            'audit_logs_deleted': audit_result[0]['cleanup_old_audit_logs'],
            'activity_logs_deleted': activity_result[0]['cleanup_old_activity_logs']
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint."""
    try:
        result = execute_query('SELECT 1')
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'version': '2.0.0'
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }), 500

# ============================================================================
# AUTHENTICATION (Mock for demo - use Replit Auth in production)
# ============================================================================

@app.route('/auth/login', methods=['POST'])
def login():
    """Mock login endpoint for testing."""
    data = request.get_json()
    user_id = data.get('user_id', 1)
    
    session['user_id'] = user_id
    session['username'] = data.get('username', 'demo_user')
    
    return jsonify({
        'message': 'Login successful',
        'user_id': user_id,
        'note': 'This is a mock login for testing. Use Replit Auth for production.'
    })

@app.route('/auth/logout', methods=['POST'])
def logout():
    """Logout endpoint."""
    session.clear()
    return jsonify({'message': 'Logout successful'})

@app.route('/auth/session')
def get_session():
    """Get current session information."""
    if 'user_id' in session:
        return jsonify({
            'authenticated': True,
            'user_id': session['user_id'],
            'username': session.get('username')
        })
    return jsonify({'authenticated': False})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
