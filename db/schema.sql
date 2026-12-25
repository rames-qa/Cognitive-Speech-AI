CREATE TABLE IF NOT EXISTS user_preferences (
    user_key TEXT PRIMARY KEY,
    preferred_lang TEXT NOT NULL DEFAULT 'en',
    default_area TEXT,
    same_tab_default BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pending_confirmations (
    confirmation_id TEXT PRIMARY KEY,
    user_key TEXT NOT NULL,
    intent TEXT NOT NULL,
    target TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS command_audit_log (
    id BIGSERIAL PRIMARY KEY,
    user_key TEXT NOT NULL,
    mode TEXT NOT NULL,
    language TEXT NOT NULL,
    raw_command TEXT NOT NULL,
    intent TEXT NOT NULL,
    status TEXT NOT NULL,
    target_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
