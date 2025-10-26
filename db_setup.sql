-- ConsentChain Database Setup
-- Tables, Stored Procedures, Triggers, Views, and Example Data

-- ============================================================================
-- 1. TABLES
-- ============================================================================

-- Drop existing objects if they exist (for clean setup)
DROP TRIGGER IF EXISTS consent_audit_trigger ON consents;
DROP FUNCTION IF EXISTS log_consent_action CASCADE;
DROP VIEW IF EXISTS dashboard_active_consents CASCADE;
DROP VIEW IF EXISTS dashboard_expiring_consents CASCADE;
DROP FUNCTION IF EXISTS add_user CASCADE;
DROP FUNCTION IF EXISTS add_consent CASCADE;
DROP FUNCTION IF EXISTS revoke_consent CASCADE;
DROP FUNCTION IF EXISTS get_active_consents CASCADE;
DROP FUNCTION IF EXISTS get_expiring_consents CASCADE;
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS consents CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(50) DEFAULT 'user' NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Consents table
CREATE TABLE consents (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    consent_type VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'active' NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Audit log table
CREATE TABLE audit_log (
    id SERIAL PRIMARY KEY,
    consent_id INTEGER REFERENCES consents(id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    action_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    old_status VARCHAR(50),
    new_status VARCHAR(50),
    details TEXT
);

-- Create indexes for better performance
CREATE INDEX idx_consents_user_id ON consents(user_id);
CREATE INDEX idx_consents_status ON consents(status);
CREATE INDEX idx_consents_expires_at ON consents(expires_at);
CREATE INDEX idx_audit_log_consent_id ON audit_log(consent_id);
CREATE INDEX idx_audit_log_action_time ON audit_log(action_time);

-- ============================================================================
-- 2. STORED PROCEDURES / FUNCTIONS
-- ============================================================================

-- Function: add_user
-- Adds a new user to the system
CREATE OR REPLACE FUNCTION add_user(
    p_username VARCHAR,
    p_email VARCHAR,
    p_role VARCHAR DEFAULT 'user'
)
RETURNS TABLE(
    id INTEGER,
    username VARCHAR,
    email VARCHAR,
    role VARCHAR,
    created_at TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    INSERT INTO users (username, email, role)
    VALUES (p_username, p_email, p_role)
    RETURNING users.id, users.username, users.email, users.role, users.created_at;
END;
$$ LANGUAGE plpgsql;

-- Function: add_consent
-- Adds a new consent for a user
CREATE OR REPLACE FUNCTION add_consent(
    p_user_id INTEGER,
    p_consent_type VARCHAR,
    p_expires_at TIMESTAMP DEFAULT NULL
)
RETURNS TABLE(
    id INTEGER,
    user_id INTEGER,
    consent_type VARCHAR,
    status VARCHAR,
    created_at TIMESTAMP,
    expires_at TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    INSERT INTO consents (user_id, consent_type, status, expires_at)
    VALUES (p_user_id, p_consent_type, 'active', p_expires_at)
    RETURNING consents.id, consents.user_id, consents.consent_type, consents.status, consents.created_at, consents.expires_at;
END;
$$ LANGUAGE plpgsql;

-- Function: revoke_consent
-- Revokes a consent by updating its status
CREATE OR REPLACE FUNCTION revoke_consent(p_consent_id INTEGER)
RETURNS TABLE(
    id INTEGER,
    user_id INTEGER,
    consent_type VARCHAR,
    status VARCHAR,
    created_at TIMESTAMP,
    expires_at TIMESTAMP,
    updated_at TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    UPDATE consents
    SET status = 'revoked', updated_at = CURRENT_TIMESTAMP
    WHERE consents.id = p_consent_id
    RETURNING consents.id, consents.user_id, consents.consent_type, consents.status, consents.created_at, consents.expires_at, consents.updated_at;
END;
$$ LANGUAGE plpgsql;

-- Function: get_active_consents
-- Returns all active consents for a specific user
CREATE OR REPLACE FUNCTION get_active_consents(p_user_id INTEGER)
RETURNS TABLE(
    id INTEGER,
    user_id INTEGER,
    consent_type VARCHAR,
    status VARCHAR,
    created_at TIMESTAMP,
    expires_at TIMESTAMP,
    updated_at TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    SELECT c.id, c.user_id, c.consent_type, c.status, c.created_at, c.expires_at, c.updated_at
    FROM consents c
    WHERE c.user_id = p_user_id AND c.status = 'active'
    ORDER BY c.created_at DESC;
END;
$$ LANGUAGE plpgsql;

-- Function: get_expiring_consents
-- Returns consents expiring within the next X days
CREATE OR REPLACE FUNCTION get_expiring_consents(p_days INTEGER)
RETURNS TABLE(
    id INTEGER,
    user_id INTEGER,
    username VARCHAR,
    email VARCHAR,
    consent_type VARCHAR,
    status VARCHAR,
    created_at TIMESTAMP,
    expires_at TIMESTAMP,
    days_until_expiry INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.id,
        c.user_id,
        u.username,
        u.email,
        c.consent_type,
        c.status,
        c.created_at,
        c.expires_at,
        EXTRACT(DAY FROM (c.expires_at - CURRENT_TIMESTAMP))::INTEGER AS days_until_expiry
    FROM consents c
    JOIN users u ON c.user_id = u.id
    WHERE c.status = 'active'
      AND c.expires_at IS NOT NULL
      AND c.expires_at BETWEEN CURRENT_TIMESTAMP AND (CURRENT_TIMESTAMP + (p_days || ' days')::INTERVAL)
    ORDER BY c.expires_at ASC;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 3. TRIGGERS
-- ============================================================================

-- Trigger function to log all consent actions
CREATE OR REPLACE FUNCTION log_consent_action()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log (consent_id, action, new_status, details)
        VALUES (NEW.id, 'INSERT', NEW.status, 'New consent created');
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log (consent_id, action, old_status, new_status, details)
        VALUES (NEW.id, 'UPDATE', OLD.status, NEW.status, 'Consent updated');
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log (consent_id, action, old_status, details)
        VALUES (OLD.id, 'DELETE', OLD.status, 'Consent deleted');
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Create trigger on consents table
CREATE TRIGGER consent_audit_trigger
AFTER INSERT OR UPDATE OR DELETE ON consents
FOR EACH ROW
EXECUTE FUNCTION log_consent_action();

-- ============================================================================
-- 4. VIEWS
-- ============================================================================

-- View: dashboard_active_consents
-- Shows the number of active consents per user
CREATE VIEW dashboard_active_consents AS
SELECT 
    u.id AS user_id,
    u.username,
    u.email,
    u.role,
    COUNT(c.id) AS active_consent_count,
    MAX(c.created_at) AS latest_consent_date
FROM users u
LEFT JOIN consents c ON u.id = c.user_id AND c.status = 'active'
GROUP BY u.id, u.username, u.email, u.role
ORDER BY active_consent_count DESC;

-- View: dashboard_expiring_consents
-- Shows consents expiring in the next 7 days
CREATE VIEW dashboard_expiring_consents AS
SELECT 
    c.id AS consent_id,
    u.id AS user_id,
    u.username,
    u.email,
    c.consent_type,
    c.status,
    c.created_at,
    c.expires_at,
    EXTRACT(DAY FROM (c.expires_at - CURRENT_TIMESTAMP))::INTEGER AS days_until_expiry
FROM consents c
JOIN users u ON c.user_id = u.id
WHERE c.status = 'active'
  AND c.expires_at IS NOT NULL
  AND c.expires_at BETWEEN CURRENT_TIMESTAMP AND (CURRENT_TIMESTAMP + INTERVAL '7 days')
ORDER BY c.expires_at ASC;

-- ============================================================================
-- 5. EXAMPLE DATA (for testing)
-- ============================================================================

-- Insert example users
INSERT INTO users (username, email, role) VALUES
    ('alice', 'alice@example.com', 'user'),
    ('bob', 'bob@example.com', 'user'),
    ('charlie', 'charlie@example.com', 'admin'),
    ('diana', 'diana@example.com', 'user');

-- Insert example consents
-- Active consents
INSERT INTO consents (user_id, consent_type, status, expires_at) VALUES
    (1, 'marketing_emails', 'active', CURRENT_TIMESTAMP + INTERVAL '30 days'),
    (1, 'data_analytics', 'active', CURRENT_TIMESTAMP + INTERVAL '90 days'),
    (2, 'marketing_emails', 'active', CURRENT_TIMESTAMP + INTERVAL '5 days'),
    (2, 'third_party_sharing', 'active', NULL),
    (3, 'marketing_emails', 'active', CURRENT_TIMESTAMP + INTERVAL '60 days'),
    (4, 'data_analytics', 'active', CURRENT_TIMESTAMP + INTERVAL '2 days');

-- Revoked consent (will trigger audit log)
INSERT INTO consents (user_id, consent_type, status, expires_at) VALUES
    (1, 'third_party_sharing', 'revoked', CURRENT_TIMESTAMP + INTERVAL '30 days');

-- Expired consent
INSERT INTO consents (user_id, consent_type, status, expires_at) VALUES
    (3, 'data_analytics', 'active', CURRENT_TIMESTAMP - INTERVAL '5 days');

-- ============================================================================
-- VERIFICATION QUERIES (for testing)
-- ============================================================================

-- Uncomment to test during development:
-- SELECT * FROM users;
-- SELECT * FROM consents;
-- SELECT * FROM audit_log;
-- SELECT * FROM dashboard_active_consents;
-- SELECT * FROM dashboard_expiring_consents;
-- SELECT * FROM get_active_consents(1);
-- SELECT * FROM get_expiring_consents(7);
