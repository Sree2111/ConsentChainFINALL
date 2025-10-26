# ConsentChain - Replit Project Documentation

## Overview
ConsentChain is a database-driven consent management system that maximizes PostgreSQL database usage and minimizes backend logic. Built with Flask and PostgreSQL (no ORM), it provides a thin API layer that exposes database functionality through stored procedures, triggers, and views.

**Current State**: Fully functional MVP with all core features implemented and tested.

## Recent Changes

### 2025-10-26 - Initial Implementation
- Created complete database schema with tables (users, consents, audit_log)
- Implemented all stored procedures (add_user, add_consent, revoke_consent, get_active_consents, get_expiring_consents)
- Added automatic audit logging trigger on consents table
- Created database views for dashboard analytics
- Built minimal Flask API with psycopg2 (no ORM)
- Initialized database with example test data
- All API endpoints tested and working correctly

## Project Architecture

### Database-First Design
- **All business logic in PostgreSQL**: Stored procedures handle core functionality
- **No ORM**: Direct connection using psycopg2 for maximum control
- **Automatic audit trail**: Database triggers log all consent actions
- **Pre-computed analytics**: Views provide efficient dashboard queries
- **Minimal backend**: Flask only handles HTTP routing and JSON serialization

### Key Components

1. **db_setup.sql** - Complete database schema with:
   - 3 tables (users, consents, audit_log)
   - 5 stored procedures for core business logic
   - 1 trigger for automatic audit logging
   - 2 views for dashboard analytics
   - Example test data

2. **app.py** - Minimal Flask API that:
   - Connects to PostgreSQL via psycopg2
   - Exposes stored procedures as REST endpoints
   - Handles JSON serialization
   - No business logic (all in database)

3. **setup_database.py** - Database initialization script

## Technology Stack
- **Backend**: Python 3.11, Flask 3.0.0
- **Database**: PostgreSQL (Replit/Neon managed)
- **Database Driver**: psycopg2-binary 2.9.9
- **No ORM**: Direct SQL for maximum database utilization

## API Endpoints

### Core Functionality
- `GET /` - API documentation
- `GET /active-consents/<user_id>` - Get active consents via stored procedure
- `GET /expiring-consents/<days>` - Get expiring consents via stored procedure

### Dashboard Analytics
- `GET /dashboard/active` - Active consents per user (database view)
- `GET /dashboard/expiring` - Consents expiring in 7 days (database view)

### User & Consent Management
- `GET /users` - List all users
- `POST /users` - Create user via add_user() stored procedure
- `POST /consents` - Create consent via add_consent() stored procedure
- `PUT /consents/<id>/revoke` - Revoke consent via revoke_consent() stored procedure

### Audit & Health
- `GET /audit-log` - View audit trail (with filtering)
- `GET /health` - Database health check

## Database Schema

### Tables
- **users**: id, username, email, role, created_at
- **consents**: id, user_id, consent_type, status, created_at, expires_at, updated_at
- **audit_log**: id, consent_id, action, action_time, old_status, new_status, details

### Stored Procedures
- **add_user(username, email, role)**: Creates user, returns user record
- **add_consent(user_id, consent_type, expires_at)**: Creates consent, returns consent record
- **revoke_consent(consent_id)**: Updates status to 'revoked', returns updated record
- **get_active_consents(user_id)**: Returns active consents for user
- **get_expiring_consents(days)**: Returns consents expiring in next X days

### Triggers
- **consent_audit_trigger**: Automatically logs INSERT/UPDATE/DELETE on consents table

### Views
- **dashboard_active_consents**: Active consent count per user with latest dates
- **dashboard_expiring_consents**: Consents expiring in next 7 days

## Environment Variables
- `DATABASE_URL` - PostgreSQL connection string
- `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` - Individual connection params

## Running the Project

1. **Database is already initialized** with schema and test data
2. **Server is running** on port 5000 via the "Server" workflow
3. Test endpoints at `http://localhost:5000/`

To reinitialize database:
```bash
python setup_database.py
```

## Example Test Data
- 4 users: alice, bob, charlie (admin), diana
- 7 consents with various types and expiration dates
- Audit log entries from consent creation and updates

## User Preferences
None specified yet.

## Future Extensions
- Role-based access control stored procedures
- Advanced consent search/filtering functions
- Scheduled cleanup of expired consents (pg_cron)
- Email notifications for expiring consents
- Web UI for consent management
- OAuth integration for authentication

## Notes
- This project demonstrates maximum PostgreSQL usage per requirements
- All business logic is in database layer (stored procedures, triggers, views)
- Flask is intentionally minimal - only HTTP routing and JSON serialization
- No ORM by design - direct psycopg2 for full database control
- Follows database-first architecture principles
