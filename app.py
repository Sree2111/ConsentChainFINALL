import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify, request
from datetime import datetime

app = Flask(__name__)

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

@app.route('/')
def index():
    """Home endpoint with API documentation."""
    return jsonify({
        'service': 'ConsentChain API',
        'version': '1.0.0',
        'description': 'Database-driven consent management system',
        'endpoints': {
            'GET /': 'API documentation',
            'GET /active-consents/<user_id>': 'Get active consents for a user',
            'GET /expiring-consents/<days>': 'Get consents expiring in next X days',
            'GET /dashboard/active': 'Get dashboard view of active consents per user',
            'GET /dashboard/expiring': 'Get dashboard view of expiring consents (7 days)',
            'POST /users': 'Create a new user (JSON: username, email, role)',
            'POST /consents': 'Create a new consent (JSON: user_id, consent_type, expires_at)',
            'PUT /consents/<consent_id>/revoke': 'Revoke a consent',
            'GET /audit-log': 'Get audit log (optional query params: consent_id, limit)',
            'GET /users': 'Get all users',
            'GET /users/<user_id>': 'Get user by ID'
        }
    })

@app.route('/active-consents/<int:user_id>')
def get_active_consents(user_id):
    """Get all active consents for a specific user."""
    try:
        result = execute_query('SELECT * FROM get_active_consents(%s)', (user_id,))
        
        consents = []
        for row in result:
            consent = dict(row)
            if consent.get('expires_at'):
                consent['expires_at'] = consent['expires_at'].isoformat()
            if consent.get('created_at'):
                consent['created_at'] = consent['created_at'].isoformat()
            if consent.get('updated_at'):
                consent['updated_at'] = consent['updated_at'].isoformat()
            consents.append(consent)
        
        return jsonify({
            'user_id': user_id,
            'count': len(consents),
            'consents': consents
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/expiring-consents/<int:days>')
def get_expiring_consents(days):
    """Get consents expiring within the next X days."""
    try:
        result = execute_query('SELECT * FROM get_expiring_consents(%s)', (days,))
        
        consents = []
        for row in result:
            consent = dict(row)
            if consent.get('expires_at'):
                consent['expires_at'] = consent['expires_at'].isoformat()
            if consent.get('created_at'):
                consent['created_at'] = consent['created_at'].isoformat()
            consents.append(consent)
        
        return jsonify({
            'days': days,
            'count': len(consents),
            'consents': consents
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/dashboard/active')
def dashboard_active():
    """Get dashboard view of active consents per user."""
    try:
        result = execute_query('SELECT * FROM dashboard_active_consents')
        
        dashboard_data = []
        for row in result:
            data = dict(row)
            if data.get('latest_consent_date'):
                data['latest_consent_date'] = data['latest_consent_date'].isoformat()
            dashboard_data.append(data)
        
        return jsonify({
            'dashboard': 'active_consents',
            'data': dashboard_data
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/dashboard/expiring')
def dashboard_expiring():
    """Get dashboard view of consents expiring in next 7 days."""
    try:
        result = execute_query('SELECT * FROM dashboard_expiring_consents')
        
        dashboard_data = []
        for row in result:
            data = dict(row)
            if data.get('expires_at'):
                data['expires_at'] = data['expires_at'].isoformat()
            if data.get('created_at'):
                data['created_at'] = data['created_at'].isoformat()
            dashboard_data.append(data)
        
        return jsonify({
            'dashboard': 'expiring_consents',
            'days': 7,
            'data': dashboard_data
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/users', methods=['GET', 'POST'])
def users():
    """Get all users or create a new user."""
    if request.method == 'GET':
        try:
            result = execute_query('SELECT * FROM users ORDER BY id')
            
            users_list = []
            for row in result:
                user = dict(row)
                if user.get('created_at'):
                    user['created_at'] = user['created_at'].isoformat()
                users_list.append(user)
            
            return jsonify({
                'count': len(users_list),
                'users': users_list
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
            
            user = dict(result[0])
            if user.get('created_at'):
                user['created_at'] = user['created_at'].isoformat()
            
            return jsonify({
                'message': 'User created successfully',
                'user': user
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
        
        user = dict(result[0])
        if user.get('created_at'):
            user['created_at'] = user['created_at'].isoformat()
        
        return jsonify({'user': user})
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
        
        consent = dict(result[0])
        if consent.get('created_at'):
            consent['created_at'] = consent['created_at'].isoformat()
        if consent.get('expires_at'):
            consent['expires_at'] = consent['expires_at'].isoformat()
        
        return jsonify({
            'message': 'Consent created successfully',
            'consent': consent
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
        
        consent = dict(result[0])
        if consent.get('created_at'):
            consent['created_at'] = consent['created_at'].isoformat()
        if consent.get('expires_at'):
            consent['expires_at'] = consent['expires_at'].isoformat()
        if consent.get('updated_at'):
            consent['updated_at'] = consent['updated_at'].isoformat()
        
        return jsonify({
            'message': 'Consent revoked successfully',
            'consent': consent
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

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
        
        audit_entries = []
        for row in result:
            entry = dict(row)
            if entry.get('action_time'):
                entry['action_time'] = entry['action_time'].isoformat()
            audit_entries.append(entry)
        
        return jsonify({
            'count': len(audit_entries),
            'audit_log': audit_entries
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
            'database': 'connected'
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
