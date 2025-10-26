# ConsentChain

A database-driven consent management system built with PostgreSQL and Flask. ConsentChain allows users to give, revoke, and track consents with automatic audit logging and analytics dashboards.

## Architecture

This project maximizes PostgreSQL database usage and minimizes backend logic:
- **All business logic is in the database** (stored procedures, triggers, views)
- **No ORM** - Direct PostgreSQL connection via psycopg2
- **Flask is a thin API layer** - Simply exposes database functionality

## Features

- **Full Consent Lifecycle**: Give, revoke, and track consents
- **Automatic Audit Logging**: All consent actions are automatically logged via triggers
- **Database-Driven Analytics**: Dashboard views for active and expiring consents
- **Stored Procedures**: All core business logic in PostgreSQL functions
- **Database Triggers**: Automatic audit trail on INSERT/UPDATE/DELETE
- **Database Views**: Pre-computed analytics for dashboards

## Database Schema

### Tables
- `users` - User accounts with roles
- `consents` - User consent records with status and expiration
- `audit_log` - Automatic audit trail of all consent actions

### Stored Procedures
- `add_user(username, email, role)` - Creates a new user
- `add_consent(user_id, consent_type, expires_at)` - Creates a new consent
- `revoke_consent(consent_id)` - Revokes a consent
- `get_active_consents(user_id)` - Returns all active consents for a user
- `get_expiring_consents(days)` - Returns consents expiring in next X days

### Triggers
- `consent_audit_trigger` - Automatically logs all INSERT/UPDATE/DELETE on consents table

### Views
- `dashboard_active_consents` - Number of active consents per user
- `dashboard_expiring_consents` - Consents expiring in next 7 days

## API Endpoints

### Core Endpoints
- `GET /` - API documentation
- `GET /active-consents/<user_id>` - Get active consents for a user
- `GET /expiring-consents/<days>` - Get consents expiring in next X days

### Dashboard Endpoints
- `GET /dashboard/active` - Active consents per user
- `GET /dashboard/expiring` - Consents expiring in next 7 days

### User Management
- `GET /users` - List all users
- `GET /users/<user_id>` - Get user by ID
- `POST /users` - Create a new user
  ```json
  {
    "username": "alice",
    "email": "alice@example.com",
    "role": "user"
  }
  ```

### Consent Management
- `POST /consents` - Create a new consent
  ```json
  {
    "user_id": 1,
    "consent_type": "marketing_emails",
    "expires_at": "2025-12-31T23:59:59"
  }
  ```
- `PUT /consents/<consent_id>/revoke` - Revoke a consent

### Audit & Health
- `GET /audit-log?consent_id=<id>&limit=<n>` - Get audit log
- `GET /health` - Health check endpoint

## Setup & Running

### Prerequisites
- Python 3.11+
- PostgreSQL database (automatically provided by Replit)

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Initialize the database:
```bash
python setup_database.py
```

3. Start the Flask server:
```bash
python app.py
```

The API will be available at `http://localhost:5000`

## Example Usage

### Get active consents for a user
```bash
curl http://localhost:5000/active-consents/1
```

### Get consents expiring in next 7 days
```bash
curl http://localhost:5000/expiring-consents/7
```

### Create a new user
```bash
curl -X POST http://localhost:5000/users \
  -H "Content-Type: application/json" \
  -d '{"username": "newuser", "email": "newuser@example.com", "role": "user"}'
```

### Create a consent
```bash
curl -X POST http://localhost:5000/consents \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "consent_type": "marketing_emails", "expires_at": "2025-12-31T23:59:59"}'
```

### Revoke a consent
```bash
curl -X PUT http://localhost:5000/consents/1/revoke
```

### View dashboard analytics
```bash
curl http://localhost:5000/dashboard/active
curl http://localhost:5000/dashboard/expiring
```

## Project Structure

```
consentchain/
├── app.py                 # Minimal Flask API layer
├── db_setup.sql          # Database schema, functions, triggers, views
├── setup_database.py     # Database initialization script
├── requirements.txt      # Python dependencies
├── templates/            # Optional HTML templates
└── static/              # Optional static assets
```

## Database-First Design Principles

1. **Business Logic in Database**: All core logic is implemented as PostgreSQL stored procedures
2. **No ORM**: Direct database connection using psycopg2 for maximum control
3. **Automatic Audit Trail**: Database triggers ensure all actions are logged
4. **Pre-computed Analytics**: Database views provide efficient dashboard queries
5. **Minimal Backend Code**: Flask only handles HTTP routing and JSON serialization

## Example Data

The database is initialized with example data:
- 4 users (alice, bob, charlie, diana)
- Various consents with different expiration dates
- Audit log entries from consent creation

## Future Extensions

- Role-based access control (RBAC) stored procedures
- Advanced consent search and filtering
- Scheduled cleanup of expired consents
- Email notifications for expiring consents
- Web UI for consent management
- OAuth integration for authentication

## Security Notes

- Database credentials are stored in environment variables
- Never expose DATABASE_URL publicly
- Use HTTPS in production
- Consider adding rate limiting for production use

## License

MIT
