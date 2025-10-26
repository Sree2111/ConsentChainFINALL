# ConsentChain - Replit Project Documentation

## Overview
ConsentChain is a database-driven consent management system that maximizes PostgreSQL database usage and minimizes backend logic. Built with Flask and PostgreSQL (no ORM), it provides a thin API layer that exposes database functionality through stored procedures, triggers, and views.

**Current State**: Fully functional v2.0 with RBAC, advanced search, email notifications, scheduled cleanup, and web dashboard.

## Recent Changes

### 2025-10-26 - v2.0 Major Feature Update
- ✅ Added role-based access control (RBAC) with permissions system
- ✅ Implemented advanced consent search with 10+ filter options
- ✅ Created email notification queue system (SendGrid ready)
- ✅ Added scheduled cleanup jobs for expired consents and old logs
- ✅ Built modern web dashboard with real-time statistics
- ✅ Extended API with 30+ new endpoints
- ✅ Added comprehensive activity logging
- ✅ Created user consent summary views
- ✅ Implemented mock authentication (OAuth ready)

### 2025-10-26 - Initial Implementation (v1.0)
- Created complete database schema with tables (users, consents, audit_log)
- Implemented all stored procedures (add_user, add_consent, revoke_consent, get_active_consents, get_expiring_consents)
- Added automatic audit logging trigger on consents table
- Created database views for dashboard analytics
- Built minimal Flask API with psycopg2 (no ORM)
- Initialized database with example test data
- All API endpoints tested and working correctly

## Project Architecture

### Database-First Design
- **All business logic in PostgreSQL**: 18+ stored procedures handle core functionality
- **No ORM**: Direct connection using psycopg2 for maximum control
- **Automatic audit trail**: Database triggers log all consent actions
- **Pre-computed analytics**: 4 views provide efficient dashboard queries
- **Minimal backend**: Flask only handles HTTP routing and JSON serialization
- **RBAC in database**: Permission checks via stored procedures
- **Queue-based async**: Email notifications use database queue

### Database Schema

#### Core Tables (v1.0)
- **users**: User accounts with roles
- **consents**: Consent records with status and expiration
- **audit_log**: Automatic audit trail of all consent actions

#### Extended Tables (v2.0)
- **permissions**: RBAC permissions (user_id, resource, action)
- **activity_log**: User activity tracking with JSONB details
- **email_queue**: Email notification queue with retry logic

#### Stored Procedures (18 total)

**Core (v1.0)**:
- add_user, add_consent, revoke_consent
- get_active_consents, get_expiring_consents

**RBAC (v2.0)**:
- check_permission, grant_permission, revoke_permission
- get_user_permissions, log_activity

**Search & Analytics (v2.0)**:
- search_consents (10+ filters), get_consent_statistics
- get_consent_types

**Email (v2.0)**:
- queue_expiry_notification, queue_expiry_notifications_batch
- get_pending_emails, mark_email_sent, mark_email_failed

**Maintenance (v2.0)**:
- cleanup_expired_consents, cleanup_old_audit_logs
- cleanup_old_activity_logs

#### Triggers
- **consent_audit_trigger**: Logs INSERT/UPDATE/DELETE on consents

#### Views
- **dashboard_active_consents**: Active consent counts per user
- **dashboard_expiring_consents**: Consents expiring in 7 days
- **user_consent_summary**: Comprehensive user statistics
- **audit_summary**: 30-day activity summary

## Technology Stack
- **Backend**: Python 3.11, Flask 3.0.0
- **Database**: PostgreSQL (Replit/Neon managed)
- **Database Driver**: psycopg2-binary 2.9.9
- **No ORM**: Direct SQL for maximum database utilization
- **Email**: SendGrid ready (optional)
- **Auth**: Mock authentication (OAuth ready)

## API Endpoints (30+ total)

### Core Consent Management
- GET /active-consents/<user_id>
- GET /expiring-consents/<days>
- POST /consents, PUT /consents/<id>/revoke

### Advanced Search (v2.0)
- POST /consents/search (10+ filters)
- GET /consents/statistics
- GET /consents/types

### User Management
- GET /users, GET /users/<id>, POST /users
- GET /users/<id>/summary (v2.0)

### RBAC (v2.0)
- GET /users/<id>/permissions
- POST /permissions/grant
- DELETE /permissions/revoke
- GET /permissions/check

### Email Notifications (v2.0)
- GET /emails/queue
- POST /emails/queue-expiry-notifications
- POST /emails/send-pending

### Dashboard & Analytics (v2.0)
- GET /dashboard/active
- GET /dashboard/expiring
- GET /dashboard/summary
- GET /dashboard/audit-summary

### Audit & Activity (v2.0)
- GET /audit-log, GET /activity-log
- POST /activity-log

### Maintenance (v2.0)
- POST /maintenance/cleanup-expired
- POST /maintenance/cleanup-logs
- GET /health

### Authentication (v2.0 - Mock)
- POST /auth/login, POST /auth/logout
- GET /auth/session

## Files

### Core Files
- **app.py**: Extended Flask API with all v2.0 features
- **app_basic.py**: Original v1.0 API (backup)
- **db_setup.sql**: Core database schema (v1.0)
- **db_extensions.sql**: RBAC, search, email, cleanup (v2.0)
- **setup_database.py**: Database initialization script

### Utilities
- **scheduler.py**: Scheduled maintenance jobs (cleanup, notify, logs)
- **email_sender.py**: SendGrid email processing
- **requirements.txt**: Flask, psycopg2-binary

### Frontend
- **templates/index.html**: Modern web dashboard with real-time stats
- **static/**: Static assets (currently empty)

### Documentation
- **README.md**: Comprehensive user documentation
- **replit.md**: This file - project memory

## Environment Variables
- `DATABASE_URL` - PostgreSQL connection string
- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` - Connection params
- `SESSION_SECRET` - Flask session secret (auto-managed by Replit)
- `SENDGRID_API_KEY` - Optional: SendGrid API key for emails
- `REPL_ID` - Replit environment (auto-set)

## Running the Project

### Server is Running
- Workflow: "Server" running `python app.py` on port 5000
- Web UI: Available at root URL
- API: Full documentation at root URL (Accept: application/json)

### Manual Commands

**Database Setup** (already done):
```bash
python setup_database.py
python -c "import os, psycopg2; conn = psycopg2.connect(os.environ.get('DATABASE_URL')); cur = conn.cursor(); cur.execute(open('db_extensions.sql').read()); conn.commit()"
```

**Scheduled Jobs**:
```bash
python scheduler.py cleanup   # Cleanup expired consents
python scheduler.py notify    # Queue expiry notifications
python scheduler.py logs      # Cleanup old logs
```

**Email Processing** (requires SendGrid setup):
```bash
python email_sender.py process
```

## Test Data
- 4 users: alice, bob, charlie (admin), diana
- 8 consents with various types and expiration dates
- Audit log entries from all consent operations
- 2 email notifications queued (bob, diana)
- 1 expired consent cleaned up

## Integration Notes

### SendGrid Email Integration
- **Status**: User dismissed the connector setup
- **Options**:
  1. Re-initiate SendGrid connector from Replit integrations
  2. Set `SENDGRID_API_KEY` secret manually
  3. Install: `pip install sendgrid`
- **Note**: Email queue works without SendGrid (stores in database)
- **Processing**: Use `email_sender.py` to send queued emails

### Replit Auth Integration
- **Status**: Not implemented (incompatible with no-ORM design)
- **Reason**: Replit Auth blueprint requires SQLAlchemy ORM
- **Workaround**: Mock authentication provided for testing
- **Production**: Consider custom OAuth implementation or API key auth
- **Note**: RBAC system is fully functional and database-driven

### pg_cron Scheduled Jobs
- **Status**: Not available in Replit PostgreSQL environment
- **Alternative**: Use `scheduler.py` manually or with external cron
- **Jobs available**:
  - cleanup_expired_consents() - Daily recommended
  - queue_expiry_notifications_batch(7) - Daily recommended
  - cleanup_old_logs(90) - Weekly recommended

## User Preferences
None specified yet.

## Known Limitations

1. **No ORM by design**: Direct SQL only (intentional for maximum DB control)
2. **SendGrid manual setup**: User dismissed connector, needs manual key
3. **No pg_cron**: Scheduled jobs require external scheduler
4. **Mock auth only**: Production needs custom OAuth or API key system
5. **Replit Auth incompatible**: Would require ORM (conflicts with design)

## Next Steps / Future Extensions

### Immediate (if requested)
- Enable SendGrid integration for actual email sending
- Implement custom OAuth (Google, GitHub) without ORM
- Set up external cron for scheduled jobs
- Add API key authentication system

### Feature Extensions
- Consent versioning and history
- Multi-language consent texts
- Webhook notifications for changes
- GraphQL API layer
- Real-time WebSocket updates
- Advanced reporting dashboards
- Consent templates and workflows
- Data export/import features
- GDPR/CCPA compliance reports

### Performance
- Connection pooling for production
- Materialized views for heavy analytics
- Database query optimization
- Horizontal API scaling

## Design Principles

1. **Database-first**: All logic in PostgreSQL stored procedures
2. **No ORM**: Direct psycopg2 for maximum control and performance
3. **Minimal backend**: Flask only handles HTTP and JSON
4. **Declarative permissions**: RBAC via database functions
5. **Audit everything**: Automatic logging via triggers
6. **Queue async work**: Email notifications in database queue
7. **Pre-compute analytics**: Use database views for dashboards
8. **Stateless API**: Easy horizontal scaling

## Testing Status

✅ All core endpoints tested and working
✅ Advanced search with filters - working
✅ RBAC permission checks - working  
✅ Email notification queuing - working
✅ Cleanup scheduler - working (1 expired consent cleaned)
✅ Statistics and analytics - working
✅ Web dashboard - functional and modern
✅ Database integrity - all constraints enforced
✅ Triggers firing correctly - audit log populated

## Architecture Review

- **Architect reviewed**: Initial v1.0 implementation passed review
- **v2.0 pending review**: All new features need final architect review
- **Code quality**: Following database-first best practices
- **Security**: Parameterized queries prevent SQL injection
- **Performance**: Indexed queries, efficient views

## Important Notes

- This project intentionally avoids ORM to maximize PostgreSQL capabilities
- All business logic MUST be in stored procedures (per requirements)
- Flask should remain a thin API layer (no business logic)
- Any new features should follow the database-first pattern
- RBAC is implemented entirely in database (no Flask middleware)
- Email queue provides reliability without external services
- Web dashboard uses vanilla JavaScript (no frameworks)
