-- ConsentChain Database Extensions
-- Role-Based Access Control, Advanced Search, Email Notifications, and Scheduled Jobs

-- ============================================================================
-- 1. ROLE-BASED ACCESS CONTROL (RBAC)
-- ============================================================================

-- Create permissions table
CREATE TABLE IF NOT EXISTS permissions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resource VARCHAR(100) NOT NULL,
    action VARCHAR(50) NOT NULL,
    granted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    granted_by INTEGER REFERENCES users(id),
    UNIQUE(user_id, resource, action)
);

CREATE INDEX idx_permissions_user_id ON permissions(user_id);
CREATE INDEX idx_permissions_resource ON permissions(resource);

-- Create activity log table for tracking all user actions
CREATE TABLE IF NOT EXISTS activity_log (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource VARCHAR(100),
    resource_id INTEGER,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    details JSONB
);

CREATE INDEX idx_activity_log_user_id ON activity_log(user_id);
CREATE INDEX idx_activity_log_created_at ON activity_log(created_at);
CREATE INDEX idx_activity_log_action ON activity_log(action);

-- Function: check_permission
-- Checks if a user has permission to perform an action on a resource
CREATE OR REPLACE FUNCTION check_permission(
    p_user_id INTEGER,
    p_resource VARCHAR,
    p_action VARCHAR
)
RETURNS BOOLEAN AS $$
DECLARE
    user_role VARCHAR;
    has_permission BOOLEAN;
BEGIN
    -- Get user role
    SELECT role INTO user_role FROM users WHERE id = p_user_id;
    
    -- Admin has all permissions
    IF user_role = 'admin' THEN
        RETURN TRUE;
    END IF;
    
    -- Check specific permissions
    SELECT EXISTS(
        SELECT 1 FROM permissions
        WHERE user_id = p_user_id
          AND resource = p_resource
          AND action = p_action
    ) INTO has_permission;
    
    -- Default permissions for regular users
    IF NOT has_permission THEN
        -- Users can read their own consents
        IF p_resource = 'consent' AND p_action = 'read' THEN
            RETURN TRUE;
        END IF;
        
        -- Users can create their own consents
        IF p_resource = 'consent' AND p_action = 'create' THEN
            RETURN TRUE;
        END IF;
        
        -- Users can revoke their own consents
        IF p_resource = 'consent' AND p_action = 'revoke' THEN
            RETURN TRUE;
        END IF;
    END IF;
    
    RETURN has_permission;
END;
$$ LANGUAGE plpgsql;

-- Function: grant_permission
-- Grants a permission to a user
CREATE OR REPLACE FUNCTION grant_permission(
    p_user_id INTEGER,
    p_resource VARCHAR,
    p_action VARCHAR,
    p_granted_by INTEGER
)
RETURNS TABLE(
    id INTEGER,
    user_id INTEGER,
    resource VARCHAR,
    action VARCHAR,
    granted_at TIMESTAMP
) AS $$
BEGIN
    -- Check if granter has admin role
    IF NOT check_permission(p_granted_by, 'permissions', 'grant') THEN
        RAISE EXCEPTION 'User % does not have permission to grant permissions', p_granted_by;
    END IF;
    
    RETURN QUERY
    INSERT INTO permissions (user_id, resource, action, granted_by)
    VALUES (p_user_id, p_resource, p_action, p_granted_by)
    ON CONFLICT (user_id, resource, action) DO UPDATE
    SET granted_at = CURRENT_TIMESTAMP, granted_by = p_granted_by
    RETURNING permissions.id, permissions.user_id, permissions.resource, permissions.action, permissions.granted_at;
END;
$$ LANGUAGE plpgsql;

-- Function: revoke_permission
-- Revokes a permission from a user
CREATE OR REPLACE FUNCTION revoke_permission(
    p_user_id INTEGER,
    p_resource VARCHAR,
    p_action VARCHAR,
    p_revoked_by INTEGER
)
RETURNS BOOLEAN AS $$
BEGIN
    -- Check if revoker has admin role
    IF NOT check_permission(p_revoked_by, 'permissions', 'grant') THEN
        RAISE EXCEPTION 'User % does not have permission to revoke permissions', p_revoked_by;
    END IF;
    
    DELETE FROM permissions
    WHERE user_id = p_user_id
      AND resource = p_resource
      AND action = p_action;
    
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- Function: get_user_permissions
-- Returns all permissions for a user
CREATE OR REPLACE FUNCTION get_user_permissions(p_user_id INTEGER)
RETURNS TABLE(
    resource VARCHAR,
    action VARCHAR,
    granted_at TIMESTAMP,
    granted_by_username VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.resource,
        p.action,
        p.granted_at,
        u.username AS granted_by_username
    FROM permissions p
    LEFT JOIN users u ON p.granted_by = u.id
    WHERE p.user_id = p_user_id
    ORDER BY p.resource, p.action;
END;
$$ LANGUAGE plpgsql;

-- Function: log_activity
-- Logs user activity
CREATE OR REPLACE FUNCTION log_activity(
    p_user_id INTEGER,
    p_action VARCHAR,
    p_resource VARCHAR DEFAULT NULL,
    p_resource_id INTEGER DEFAULT NULL,
    p_details JSONB DEFAULT NULL
)
RETURNS INTEGER AS $$
DECLARE
    activity_id INTEGER;
BEGIN
    INSERT INTO activity_log (user_id, action, resource, resource_id, details)
    VALUES (p_user_id, p_action, p_resource, p_resource_id, p_details)
    RETURNING id INTO activity_id;
    
    RETURN activity_id;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 2. ADVANCED CONSENT SEARCH AND FILTERING
-- ============================================================================

-- Function: search_consents
-- Advanced search with multiple filter options
CREATE OR REPLACE FUNCTION search_consents(
    p_user_id INTEGER DEFAULT NULL,
    p_consent_type VARCHAR DEFAULT NULL,
    p_status VARCHAR DEFAULT NULL,
    p_min_created_at TIMESTAMP DEFAULT NULL,
    p_max_created_at TIMESTAMP DEFAULT NULL,
    p_min_expires_at TIMESTAMP DEFAULT NULL,
    p_max_expires_at TIMESTAMP DEFAULT NULL,
    p_days_to_expiry INTEGER DEFAULT NULL,
    p_limit INTEGER DEFAULT 100,
    p_offset INTEGER DEFAULT 0
)
RETURNS TABLE(
    id INTEGER,
    user_id INTEGER,
    username VARCHAR,
    email VARCHAR,
    consent_type VARCHAR,
    status VARCHAR,
    created_at TIMESTAMP,
    expires_at TIMESTAMP,
    updated_at TIMESTAMP,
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
        c.updated_at,
        CASE 
            WHEN c.expires_at IS NOT NULL THEN
                EXTRACT(DAY FROM (c.expires_at - CURRENT_TIMESTAMP))::INTEGER
            ELSE NULL
        END AS days_until_expiry
    FROM consents c
    JOIN users u ON c.user_id = u.id
    WHERE
        (p_user_id IS NULL OR c.user_id = p_user_id)
        AND (p_consent_type IS NULL OR c.consent_type = p_consent_type)
        AND (p_status IS NULL OR c.status = p_status)
        AND (p_min_created_at IS NULL OR c.created_at >= p_min_created_at)
        AND (p_max_created_at IS NULL OR c.created_at <= p_max_created_at)
        AND (p_min_expires_at IS NULL OR c.expires_at >= p_min_expires_at)
        AND (p_max_expires_at IS NULL OR c.expires_at <= p_max_expires_at)
        AND (
            p_days_to_expiry IS NULL 
            OR (
                c.expires_at IS NOT NULL 
                AND c.expires_at BETWEEN CURRENT_TIMESTAMP 
                AND (CURRENT_TIMESTAMP + (p_days_to_expiry || ' days')::INTERVAL)
            )
        )
    ORDER BY c.created_at DESC
    LIMIT p_limit
    OFFSET p_offset;
END;
$$ LANGUAGE plpgsql;

-- Function: get_consent_statistics
-- Returns statistics about consents
CREATE OR REPLACE FUNCTION get_consent_statistics(p_user_id INTEGER DEFAULT NULL)
RETURNS TABLE(
    total_consents BIGINT,
    active_consents BIGINT,
    revoked_consents BIGINT,
    expired_consents BIGINT,
    expiring_soon BIGINT,
    consent_types JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COUNT(*) AS total_consents,
        COUNT(*) FILTER (WHERE status = 'active' AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)) AS active_consents,
        COUNT(*) FILTER (WHERE status = 'revoked') AS revoked_consents,
        COUNT(*) FILTER (WHERE status = 'active' AND expires_at IS NOT NULL AND expires_at < CURRENT_TIMESTAMP) AS expired_consents,
        COUNT(*) FILTER (WHERE status = 'active' AND expires_at IS NOT NULL AND expires_at BETWEEN CURRENT_TIMESTAMP AND CURRENT_TIMESTAMP + INTERVAL '7 days') AS expiring_soon,
        jsonb_object_agg(consent_type, type_count) AS consent_types
    FROM (
        SELECT 
            c.status,
            c.expires_at,
            c.consent_type,
            COUNT(*) AS type_count
        FROM consents c
        WHERE p_user_id IS NULL OR c.user_id = p_user_id
        GROUP BY c.status, c.expires_at, c.consent_type
    ) AS consent_data;
END;
$$ LANGUAGE plpgsql;

-- Function: get_consent_types
-- Returns all unique consent types in the system
CREATE OR REPLACE FUNCTION get_consent_types()
RETURNS TABLE(
    consent_type VARCHAR,
    count BIGINT,
    active_count BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.consent_type,
        COUNT(*) AS count,
        COUNT(*) FILTER (WHERE c.status = 'active') AS active_count
    FROM consents c
    GROUP BY c.consent_type
    ORDER BY count DESC;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 3. EMAIL NOTIFICATION FUNCTIONS
-- ============================================================================

-- Create email notifications queue table
CREATE TABLE IF NOT EXISTS email_queue (
    id SERIAL PRIMARY KEY,
    recipient_email VARCHAR(255) NOT NULL,
    subject VARCHAR(500) NOT NULL,
    body TEXT NOT NULL,
    template VARCHAR(100),
    template_data JSONB,
    status VARCHAR(50) DEFAULT 'pending',
    scheduled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sent_at TIMESTAMP,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_email_queue_status ON email_queue(status);
CREATE INDEX idx_email_queue_scheduled_at ON email_queue(scheduled_at);

-- Function: queue_expiry_notification
-- Queues email notifications for expiring consents
CREATE OR REPLACE FUNCTION queue_expiry_notification(
    p_consent_id INTEGER,
    p_days_before INTEGER DEFAULT 7
)
RETURNS INTEGER AS $$
DECLARE
    consent_record RECORD;
    email_id INTEGER;
    email_body TEXT;
BEGIN
    -- Get consent details
    SELECT 
        c.id,
        c.consent_type,
        c.expires_at,
        u.email,
        u.username
    INTO consent_record
    FROM consents c
    JOIN users u ON c.user_id = u.id
    WHERE c.id = p_consent_id;
    
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Consent % not found', p_consent_id;
    END IF;
    
    -- Create email body
    email_body := format(
        'Dear %s,

Your consent for "%s" is expiring soon on %s.

Please review and renew your consent if you wish to continue.

Consent ID: %s

Best regards,
ConsentChain Team',
        consent_record.username,
        consent_record.consent_type,
        consent_record.expires_at,
        consent_record.id
    );
    
    -- Queue the email
    INSERT INTO email_queue (
        recipient_email,
        subject,
        body,
        template,
        template_data,
        scheduled_at
    )
    VALUES (
        consent_record.email,
        'Consent Expiring Soon: ' || consent_record.consent_type,
        email_body,
        'consent_expiry',
        jsonb_build_object(
            'consent_id', consent_record.id,
            'consent_type', consent_record.consent_type,
            'expires_at', consent_record.expires_at,
            'username', consent_record.username
        ),
        consent_record.expires_at - (p_days_before || ' days')::INTERVAL
    )
    RETURNING id INTO email_id;
    
    RETURN email_id;
END;
$$ LANGUAGE plpgsql;

-- Function: queue_expiry_notifications_batch
-- Queue notifications for all consents expiring soon
CREATE OR REPLACE FUNCTION queue_expiry_notifications_batch(p_days INTEGER DEFAULT 7)
RETURNS TABLE(
    consent_id INTEGER,
    email_id INTEGER,
    recipient_email VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    WITH expiring_consents AS (
        SELECT c.id, c.user_id, c.consent_type, c.expires_at, u.email
        FROM consents c
        JOIN users u ON c.user_id = u.id
        WHERE c.status = 'active'
          AND c.expires_at IS NOT NULL
          AND c.expires_at BETWEEN CURRENT_TIMESTAMP AND (CURRENT_TIMESTAMP + (p_days || ' days')::INTERVAL)
          AND NOT EXISTS (
              SELECT 1 FROM email_queue eq
              WHERE eq.template_data->>'consent_id' = c.id::TEXT
                AND eq.status IN ('pending', 'sent')
                AND eq.created_at > CURRENT_TIMESTAMP - INTERVAL '24 hours'
          )
    )
    SELECT 
        ec.id AS consent_id,
        queue_expiry_notification(ec.id, p_days) AS email_id,
        ec.email AS recipient_email
    FROM expiring_consents ec;
END;
$$ LANGUAGE plpgsql;

-- Function: get_pending_emails
-- Get pending emails from the queue
CREATE OR REPLACE FUNCTION get_pending_emails(p_limit INTEGER DEFAULT 10)
RETURNS TABLE(
    id INTEGER,
    recipient_email VARCHAR,
    subject VARCHAR,
    body TEXT,
    template VARCHAR,
    template_data JSONB,
    scheduled_at TIMESTAMP
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        eq.id,
        eq.recipient_email,
        eq.subject,
        eq.body,
        eq.template,
        eq.template_data,
        eq.scheduled_at
    FROM email_queue eq
    WHERE eq.status = 'pending'
      AND eq.scheduled_at <= CURRENT_TIMESTAMP
      AND eq.retry_count < 3
    ORDER BY eq.scheduled_at ASC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

-- Function: mark_email_sent
-- Mark an email as sent
CREATE OR REPLACE FUNCTION mark_email_sent(p_email_id INTEGER)
RETURNS BOOLEAN AS $$
BEGIN
    UPDATE email_queue
    SET status = 'sent', sent_at = CURRENT_TIMESTAMP
    WHERE id = p_email_id;
    
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- Function: mark_email_failed
-- Mark an email as failed
CREATE OR REPLACE FUNCTION mark_email_failed(
    p_email_id INTEGER,
    p_error_message TEXT
)
RETURNS BOOLEAN AS $$
BEGIN
    UPDATE email_queue
    SET 
        status = CASE 
            WHEN retry_count >= 2 THEN 'failed'
            ELSE 'pending'
        END,
        error_message = p_error_message,
        retry_count = retry_count + 1
    WHERE id = p_email_id;
    
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 4. SCHEDULED CLEANUP FUNCTIONS
-- ============================================================================

-- Function: cleanup_expired_consents
-- Automatically updates status of expired consents
CREATE OR REPLACE FUNCTION cleanup_expired_consents()
RETURNS TABLE(
    consent_id INTEGER,
    user_id INTEGER,
    consent_type VARCHAR,
    old_status VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    UPDATE consents c
    SET status = 'expired', updated_at = CURRENT_TIMESTAMP
    WHERE c.status = 'active'
      AND c.expires_at IS NOT NULL
      AND c.expires_at < CURRENT_TIMESTAMP
    RETURNING c.id, c.user_id, c.consent_type, 'active'::VARCHAR;
END;
$$ LANGUAGE plpgsql;

-- Function: cleanup_old_audit_logs
-- Removes audit logs older than specified days
CREATE OR REPLACE FUNCTION cleanup_old_audit_logs(p_days_to_keep INTEGER DEFAULT 90)
RETURNS BIGINT AS $$
DECLARE
    deleted_count BIGINT;
BEGIN
    DELETE FROM audit_log
    WHERE action_time < CURRENT_TIMESTAMP - (p_days_to_keep || ' days')::INTERVAL;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Function: cleanup_old_activity_logs
-- Removes activity logs older than specified days
CREATE OR REPLACE FUNCTION cleanup_old_activity_logs(p_days_to_keep INTEGER DEFAULT 90)
RETURNS BIGINT AS $$
DECLARE
    deleted_count BIGINT;
BEGIN
    DELETE FROM activity_log
    WHERE created_at < CURRENT_TIMESTAMP - (p_days_to_keep || ' days')::INTERVAL;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 5. ENHANCED VIEWS
-- ============================================================================

-- View: user_consent_summary
-- Comprehensive summary of user consents
CREATE OR REPLACE VIEW user_consent_summary AS
SELECT 
    u.id AS user_id,
    u.username,
    u.email,
    u.role,
    COUNT(c.id) AS total_consents,
    COUNT(c.id) FILTER (WHERE c.status = 'active') AS active_consents,
    COUNT(c.id) FILTER (WHERE c.status = 'revoked') AS revoked_consents,
    COUNT(c.id) FILTER (WHERE c.status = 'expired') AS expired_consents,
    COUNT(c.id) FILTER (
        WHERE c.status = 'active' 
        AND c.expires_at IS NOT NULL 
        AND c.expires_at BETWEEN CURRENT_TIMESTAMP AND CURRENT_TIMESTAMP + INTERVAL '7 days'
    ) AS expiring_soon,
    MAX(c.created_at) AS latest_consent_date,
    jsonb_agg(
        DISTINCT c.consent_type
    ) FILTER (WHERE c.consent_type IS NOT NULL) AS consent_types
FROM users u
LEFT JOIN consents c ON u.id = c.user_id
GROUP BY u.id, u.username, u.email, u.role;

-- View: audit_summary
-- Summary of audit trail activities
CREATE OR REPLACE VIEW audit_summary AS
SELECT 
    DATE(action_time) AS audit_date,
    action,
    COUNT(*) AS action_count,
    COUNT(DISTINCT consent_id) AS unique_consents
FROM audit_log
WHERE action_time >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(action_time), action
ORDER BY audit_date DESC, action_count DESC;

-- ============================================================================
-- GRANT PERMISSIONS TO ADMIN USERS
-- ============================================================================

-- Grant all permissions to existing admin users
DO $$
DECLARE
    admin_user RECORD;
BEGIN
    FOR admin_user IN SELECT id FROM users WHERE role = 'admin'
    LOOP
        -- Grant admin permissions
        INSERT INTO permissions (user_id, resource, action, granted_by)
        VALUES 
            (admin_user.id, 'permissions', 'grant', admin_user.id),
            (admin_user.id, 'users', 'create', admin_user.id),
            (admin_user.id, 'users', 'update', admin_user.id),
            (admin_user.id, 'users', 'delete', admin_user.id),
            (admin_user.id, 'consents', 'delete', admin_user.id)
        ON CONFLICT (user_id, resource, action) DO NOTHING;
    END LOOP;
END $$;
