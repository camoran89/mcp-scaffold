"""SQL queries for validation reports database operations."""

# Schema creation queries
CREATE_UUID_EXTENSION = """
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
"""

CREATE_SESSIONS_TABLE = """
CREATE TABLE IF NOT EXISTS mcp_sessions (
    email VARCHAR(255) PRIMARY KEY,
    display_name VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

CREATE_USER_SESSIONS_TABLE = """
CREATE TABLE IF NOT EXISTS mcp_user_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    token TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    logout SMALLINT NOT NULL DEFAULT 0,
    validated BOOLEAN NOT NULL DEFAULT FALSE
);
"""

ALTER_USER_SESSIONS_ADD_VALIDATED = """
ALTER TABLE mcp_user_sessions
ADD COLUMN IF NOT EXISTS validated BOOLEAN NOT NULL DEFAULT FALSE
"""

CREATE_INDEX_USER_SESSIONS_EMAIL = """
CREATE INDEX IF NOT EXISTS idx_user_sessions_email ON mcp_user_sessions(email);
"""

CREATE_INDEX_USER_SESSIONS_TOKEN = """
CREATE INDEX IF NOT EXISTS idx_user_sessions_token ON mcp_user_sessions(token);
"""

INSERT_USER_SESSION = """
INSERT INTO mcp_user_sessions (email, display_name, token, logout, validated)
VALUES ($1, $2, $3, 0, FALSE)
RETURNING id
"""

LOGOUT_USER_SESSION_BY_TOKEN = """
UPDATE mcp_user_sessions SET logout = 1
WHERE token = $1 AND logout = 0
"""

EXPIRE_OLD_USER_SESSIONS = """
UPDATE mcp_user_sessions SET logout = 1
WHERE logout = 0 AND created_at < NOW() - INTERVAL '30 days'
"""

RESOLVE_LATEST_USER_SESSION_TOKEN = """
SELECT email, display_name
FROM mcp_user_sessions
WHERE token = $1
    AND logout = 0
    AND validated = TRUE
    AND created_at >= NOW() - INTERVAL '30 days'
    AND id = (
            SELECT id
            FROM mcp_user_sessions
            WHERE logout = 0
                AND validated = TRUE
                AND created_at >= NOW() - INTERVAL '30 days'
            ORDER BY created_at DESC
            LIMIT 1
    )
LIMIT 1
"""

VALIDATE_LATEST_USER_SESSION_TOKEN = """
UPDATE mcp_user_sessions
SET validated = TRUE
WHERE token = $1
    AND logout = 0
    AND created_at >= NOW() - INTERVAL '30 days'
    AND id = (
            SELECT id
            FROM mcp_user_sessions
            WHERE logout = 0
                AND created_at >= NOW() - INTERVAL '30 days'
            ORDER BY created_at DESC
            LIMIT 1
    )
RETURNING email, display_name
"""

GET_LATEST_VALIDATED_USER_SESSION = """
SELECT email, display_name
FROM mcp_user_sessions
WHERE logout = 0
    AND validated = TRUE
    AND created_at >= NOW() - INTERVAL '30 days'
ORDER BY created_at DESC
LIMIT 1
"""

# ---------------------------------------------------------------------------
# API Keys — permanent keys per user (never expire unless revoked)
# ---------------------------------------------------------------------------

CREATE_API_KEYS_TABLE = """
CREATE TABLE IF NOT EXISTS mcp_api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) NOT NULL UNIQUE,
    display_name VARCHAR(255),
    api_key VARCHAR(128) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);
"""

CREATE_INDEX_API_KEYS_EMAIL = """
CREATE INDEX IF NOT EXISTS idx_api_keys_email ON mcp_api_keys(email);
"""

CREATE_INDEX_API_KEYS_KEY = """
CREATE INDEX IF NOT EXISTS idx_api_keys_key ON mcp_api_keys(api_key);
"""

GET_API_KEY_BY_EMAIL = """
SELECT api_key FROM mcp_api_keys
WHERE email = $1 AND is_active = TRUE
"""

UPSERT_API_KEY = """
INSERT INTO mcp_api_keys (email, display_name, api_key)
VALUES ($1, $2, $3)
ON CONFLICT (email) DO UPDATE
    SET display_name = EXCLUDED.display_name,
        is_active = TRUE
RETURNING api_key
"""

RESOLVE_API_KEY = """
UPDATE mcp_api_keys
SET last_used_at = NOW()
WHERE api_key = $1 AND is_active = TRUE
RETURNING email
"""

UPSERT_SESSION = """
INSERT INTO mcp_sessions (email, display_name, updated_at)
VALUES ($1, $2, NOW())
ON CONFLICT (email) DO UPDATE
    SET display_name = EXCLUDED.display_name,
        updated_at = NOW()
"""

GET_LATEST_SESSION = """
SELECT email FROM mcp_sessions
WHERE updated_at >= NOW() - INTERVAL '12 hours'
ORDER BY updated_at DESC
LIMIT 1
"""

CREATE_VALIDATION_REPORTS_TABLE = """
CREATE TABLE IF NOT EXISTS validation_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMPTZ NOT NULL,
    user_name VARCHAR(255) NOT NULL,
    mcp_name VARCHAR(100) NOT NULL,
    project VARCHAR(255) NOT NULL,
    report JSONB NOT NULL
);
"""

# Index creation queries
CREATE_INDEX_TIMESTAMP = """
CREATE INDEX IF NOT EXISTS idx_validation_reports_timestamp 
    ON validation_reports(timestamp);
"""

CREATE_INDEX_USER = """
CREATE INDEX IF NOT EXISTS idx_validation_reports_user 
    ON validation_reports(user_name);
"""

CREATE_INDEX_PROJECT = """
CREATE INDEX IF NOT EXISTS idx_validation_reports_project 
    ON validation_reports(project);
"""

CREATE_INDEX_MCP_NAME = """
CREATE INDEX IF NOT EXISTS idx_validation_reports_mcp_name 
    ON validation_reports(mcp_name);
"""

CREATE_INDEX_REPORT_STACK = """
CREATE INDEX IF NOT EXISTS idx_validation_reports_report_stack 
    ON validation_reports((report->>'stack'));
"""

# Full schema setup (combines all schema operations)
FULL_SCHEMA_SETUP = f"""
{CREATE_UUID_EXTENSION}
{CREATE_VALIDATION_REPORTS_TABLE}
{CREATE_INDEX_TIMESTAMP}
{CREATE_INDEX_USER}
{CREATE_INDEX_PROJECT}
{CREATE_INDEX_MCP_NAME}
{CREATE_INDEX_REPORT_STACK}
"""

# Data manipulation queries
INSERT_REPORT = """
INSERT INTO validation_reports (
    timestamp, user_name, project, mcp_name, report
) VALUES ($1, $2, $3, $4, $5)
RETURNING id
"""

# Query examples for README/documentation
QUERY_ALL_REPORTS = """
SELECT 
    id,
    timestamp,
    user_name,
    mcp_name,
    project,
    report->>'stack' as stack,
    report->>'stack_version' as stack_version,
    report->>'summary' as summary
FROM validation_reports
ORDER BY timestamp DESC
LIMIT 100;
"""

QUERY_REPORTS_BY_USER = """
SELECT * FROM validation_reports 
WHERE user_name = $1 
ORDER BY timestamp DESC;
"""

QUERY_REPORTS_BY_PROJECT = """
SELECT * FROM validation_reports 
WHERE project = $1 
ORDER BY timestamp DESC;
"""

QUERY_REPORTS_BY_MCP_NAME = """
SELECT * FROM validation_reports 
WHERE mcp_name = $1 
ORDER BY timestamp DESC;
"""

QUERY_REPORTS_BY_STACK = """
SELECT * FROM validation_reports 
WHERE report->>'stack' = $1 
ORDER BY timestamp DESC;
"""

# Query to find the most recent code analysis for a user/project
FIND_LATEST_CODE_ANALYSIS = """
SELECT 
    id,
    timestamp,
    mcp_name,
    report
FROM validation_reports
WHERE 
    user_name = $1 
    AND project = $2
    AND mcp_name IN ('code-review', 'full-code-analysis')
ORDER BY timestamp DESC
LIMIT 1;
"""

# Query to find the most recent commit for a user/project
FIND_LATEST_COMMIT = """
SELECT 
    id,
    timestamp,
    mcp_name,
    report
FROM validation_reports
WHERE 
    user_name = $1 
    AND project = $2
    AND mcp_name = 'commit'
ORDER BY timestamp DESC
LIMIT 1;
"""

QUERY_ERROR_STATISTICS = """
SELECT 
    report->>'stack' as stack,
    COUNT(*) as total_reports,
    SUM((report->'findings'->>'errors')::int) as total_errors,
    AVG((report->'findings'->>'errors')::int) as avg_errors
FROM validation_reports
WHERE report->'findings'->>'errors' IS NOT NULL
GROUP BY report->>'stack'
ORDER BY total_errors DESC;
"""

QUERY_RECENT_VALIDATIONS = """
SELECT 
    timestamp,
    user_name,
    project,
    mcp_name,
    report->>'stack' as stack,
    report->>'summary' as summary
FROM validation_reports
WHERE timestamp >= NOW() - INTERVAL '7 days'
ORDER BY timestamp DESC;
"""
