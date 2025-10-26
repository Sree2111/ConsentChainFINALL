# ConsentChain v2.0

A database-driven consent management system built with PostgreSQL and Flask. ConsentChain allows users to give, revoke, and track consents with automatic audit logging, role-based access control, advanced search, email notifications, and analytics dashboards.

## Architecture

This project maximizes PostgreSQL database usage and minimizes backend logic:
- **All business logic is in the database** (stored procedures, triggers, views)
- **No ORM** - Direct PostgreSQL connection via psycopg2
- **Flask is a thin API layer** - Simply exposes database functionality
- **Database-first design** - Leverages PostgreSQL's full power

## ✨ Features

### Core Consent Management
- **Full Consent Lifecycle**: Give, revoke, and track consents
- **Automatic Audit Logging**: All consent actions are automatically logged via triggers
- **Database-Driven Analytics**: Dashboard views for active and expiring consents
- **Stored Procedures**: All core business logic in PostgreSQL functions
- **Database Triggers**: Automatic audit trail on INSERT/UPDATE/DELETE
- **Database Views**: Pre-computed analytics for dashboards

### Advanced Features
- **🔐 Role-Based Access Control (RBAC)**: Granular permission system with database-driven checks
- **🔍 Advanced Search & Filtering**: Powerful consent search with multiple filter options
- **📧 Email Notifications**: Queue-based system for expiry alerts (SendGrid ready)
- **🔄 Scheduled Cleanup**: Automated jobs to expire consents and clean old logs
- **📊 Comprehensive Analytics**: Real-time statistics and user summaries
- **🎨 Web Dashboard**: Modern, responsive UI for consent management
- **🔒 OAuth Ready**: Prepared for Replit Auth integration

## Database Schema

### Core Tables
- **users** - User accounts with roles
- **consents** - User consent records with status and expiration
- **audit_log** - Automatic audit trail of all consent actions

### Advanced Tables
- **permissions** - Role-based access control permissions
- **activity_log** - User activity tracking
- **email_queue** - Email notification queue with retry logic

### Stored Procedures (18 total)

#### Core Procedures
- `add_user(username, email, role)` - Creates a new user
- `add_consent(user_id, consent_type, expires_at)` - Creates a new consent
- `revoke_consent(consent_id)` - Revokes a consent
- `get_active_consents(user_id)` - Returns all active consents for a user
- `get_expiring_consents(days)` - Returns consents expiring in next X days

#### RBAC Procedures
- `check_permission(user_id, resource, action)` - Check if user has permission
- `grant_permission(user_id, resource, action, granted_by)` - Grant permission
- `revoke_permission(user_id, resource, action, revoked_by)` - Revoke permission
- `get_user_permissions(user_id)` - Get all user permissions
- `log_activity(user_id, action, resource, resource_id, details)` - Log user activity

#### Advanced Search & Analytics
- `search_consents(...)` - Advanced search with 10+ filter options
- `get_consent_statistics(user_id)` - Get consent statistics
- `get_consent_types()` - Get all consent types with counts

#### Email & Notifications
- `queue_expiry_notification(consent_id, days_before)` - Queue single notification
- `queue_expiry_notifications_batch(days)` - Queue batch notifications
- `get_pending_emails(limit)` - Get pending emails to send
- `mark_email_sent(email_id)` - Mark email as sent
- `mark_email_failed(email_id, error)` - Mark email as failed

#### Maintenance
- `cleanup_expired_consents()` - Update expired consent status
- `cleanup_old_audit_logs(days)` - Remove old audit logs
- `cleanup_old_activity_logs(days)` - Remove old activity logs

### Triggers
- **consent_audit_trigger** - Automatically logs all INSERT/UPDATE/DELETE on consents table

### Views
- **dashboard_active_consents** - Number of active consents per user
- **dashboard_expiring_consents** - Consents expiring in next 7 days
- **user_consent_summary** - Comprehensive user consent summary with statistics
- **audit_summary** - 30-day audit activity summary

## API Endpoints

### Core Consent Management
- `GET /active-consents/<user_id>` - Get active consents for a user
- `GET /expiring-consents/<days>` - Get consents expiring in next X days
- `POST /consents` - Create a new consent
- `PUT /consents/<consent_id>/revoke` - Revoke a consent

### Advanced Search & Filtering
- `POST /consents/search` - Advanced search with filters (user_id, consent_type, status, dates, etc.)
- `GET /consents/statistics` - Get consent statistics
- `GET /consents/types` - Get all consent types with counts

### User Management
- `GET /users` - List all users
- `GET /users/<user_id>` - Get user by ID
- `POST /users` - Create a new user
- `GET /users/<user_id>/summary` - Get user consent summary

### RBAC & Permissions
- `GET /users/<user_id>/permissions` - Get user permissions
- `POST /permissions/grant` - Grant permission (admin only)
- `DELETE /permissions/revoke` - Revoke permission (admin only)
- `GET /permissions/check?user_id=X&resource=Y&action=Z` - Check permission

### Email Notifications
- `GET /emails/queue?status=pending` - Get email queue status
- `POST /emails/queue-expiry-notifications` - Queue expiry notifications
- `POST /emails/send-pending` - Process pending emails (with SendGrid)

### Dashboard & Analytics
- `GET /dashboard/active` - Active consents per user
- `GET /dashboard/expiring` - Expiring consents (7 days)
- `GET /dashboard/summary` - User consent summary
- `GET /dashboard/audit-summary` - Audit summary (30 days)

### Audit & Activity
- `GET /audit-log?consent_id=X&limit=Y` - Get audit log
- `GET /activity-log?user_id=X&limit=Y` - Get activity log
- `POST /activity-log` - Log activity

### Maintenance
- `POST /maintenance/cleanup-expired` - Run cleanup job
- `POST /maintenance/cleanup-logs` - Cleanup old logs
- `GET /health` - Health check

### Authentication (Mock)
- `POST /auth/login` - Mock login for testing
- `POST /auth/logout` - Logout
- `GET /auth/session` - Get current session

## Setup & Running

### Prerequisites
- Python 3.11+
- PostgreSQL database (automatically provided by Replit)

### Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Initialize the database:**
```bash
python setup_database.py
python -c "
import os, psycopg2
conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
cur = conn.cursor()
with open('db_extensions.sql', 'r') as f:
    cur.execute(f.read())
conn.commit()
"
```

3. **Start the Flask server:**
```bash
python app.py
```

The API will be available at `http://localhost:5000`

### Optional: Email Notifications

To enable email notifications with SendGrid:

1. **Option A: Use Replit SendGrid Connector** (Recommended)
   - Set up the SendGrid connector in Replit
   - Credentials will be automatically managed

2. **Option B: Manual Setup**
   - Add `SENDGRID_API_KEY` to your environment secrets
   - Install SendGrid: `pip install sendgrid`

3. **Process email queue:**
```bash
python email_sender.py process
```

## Scheduled Jobs

Run these commands manually or set up cron jobs:

```bash
# Cleanup expired consents (recommended: daily)
python scheduler.py cleanup

# Queue expiry notifications (recommended: daily)
python scheduler.py notify

# Cleanup old logs (recommended: weekly)
python scheduler.py logs
```

Or schedule all jobs using `scheduler.py`.

## Example Usage

### Advanced Consent Search
```bash
curl -X POST http://localhost:5000/consents/search \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "status": "active",
    "days_to_expiry": 30,
    "limit": 10
  }'
```

### Grant Permission (RBAC)
```bash
curl -X POST http://localhost:5000/permissions/grant \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 2,
    "resource": "consents",
    "action": "delete",
    "granted_by": 3
  }'
```

### Queue Email Notifications
```bash
curl -X POST http://localhost:5000/emails/queue-expiry-notifications \
  -H "Content-Type: application/json" \
  -d '{"days": 7}'
```

### Get User Statistics
```bash
curl http://localhost:5000/users/1/summary
```

### Run Cleanup Job
```bash
curl -X POST http://localhost:5000/maintenance/cleanup-expired
```

## Web Dashboard

Access the web dashboard by opening the root URL in a browser:
```
http://localhost:5000/
```

Features:
- Real-time statistics
- Quick actions (refresh, notifications, cleanup)
- Recent consents table
- Feature overview
- Direct links to API endpoints

## Project Structure

```
consentchain/
├── app.py                      # Extended Flask API with all features
├── app_basic.py               # Original basic API (backup)
├── db_setup.sql               # Core database schema
├── db_extensions.sql          # RBAC, search, email, cleanup extensions
├── setup_database.py          # Database initialization
├── scheduler.py               # Scheduled maintenance jobs
├── email_sender.py            # Email processing with SendGrid
├── requirements.txt           # Python dependencies
├── templates/
│   └── index.html            # Web dashboard UI
├── static/                    # Static assets (optional)
├── README.md                  # This file
└── replit.md                 # Project documentation for Replit
```

## Database-First Design Principles

1. **Business Logic in Database**: All core logic is implemented as PostgreSQL stored procedures
2. **No ORM**: Direct database connection using psycopg2 for maximum control
3. **Automatic Audit Trail**: Database triggers ensure all actions are logged
4. **Pre-computed Analytics**: Database views provide efficient dashboard queries
5. **Minimal Backend Code**: Flask only handles HTTP routing and JSON serialization
6. **Declarative Permissions**: RBAC implemented entirely in database functions
7. **Queue-Based Async**: Email notifications use database queue for reliability

## Authentication & Security

### Current Setup
- Mock authentication for testing/demo
- Session-based authentication ready
- RBAC permissions system fully functional

### Production Setup Options

1. **Replit Auth** (Recommended for Replit deployments)
   - Note: Requires SQLAlchemy ORM (incompatible with our no-ORM design)
   - Alternative: Implement custom Replit Auth integration without ORM
   
2. **Custom OAuth**
   - Integrate Google, GitHub, or other OAuth providers
   - Store tokens in database using existing sessions
   
3. **API Keys**
   - Generate API keys stored in database
   - Validate via stored procedures

## Performance & Scaling

- **Database Connection Pooling**: Recommended for production
- **Indexed Queries**: All frequently accessed columns are indexed
- **View Caching**: PostgreSQL materialized views can be used for heavy analytics
- **Background Jobs**: Email queue and cleanup jobs run independently
- **Stateless API**: Easy to scale horizontally

## Future Enhancements

- Consent versioning and history tracking
- Multi-language support for consent texts
- Webhook notifications for consent changes
- GraphQL API layer
- Real-time WebSocket updates
- Advanced analytics and reporting
- Consent templates and workflows
- Data export and portability features
- Compliance reporting (GDPR, CCPA, etc.)

## Notes for Replit Environment

- **SendGrid Integration**: User dismissed the connector setup. To enable emails:
  - Set `SENDGRID_API_KEY` secret manually, OR
  - Re-initiate the SendGrid connector setup from Replit integrations
- **Replit Auth**: Requires SQLAlchemy ORM which conflicts with our no-ORM design
  - Mock authentication is provided for testing
  - Consider custom OAuth implementation for production
- **Scheduled Jobs**: pg_cron not available; use `scheduler.py` with external cron or Replit scheduled tasks

## License

MIT
