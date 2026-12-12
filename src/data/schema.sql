CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    email_encrypted TEXT,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student'
        CHECK (role IN ('student', 'helper', 'admin', 'auditor')),
    failed_login_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    session_token TEXT,
    session_expires TEXT
);

CREATE TABLE IF NOT EXISTS roles (
    name TEXT PRIMARY KEY,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS permissions (
    name TEXT PRIMARY KEY,
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_name TEXT NOT NULL REFERENCES roles(name),
    permission_name TEXT NOT NULL REFERENCES permissions(name),
    PRIMARY KEY (role_name, permission_name)
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    taken_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (skill_id) REFERENCES skills(id)
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id INTEGER NOT NULL,
    helper_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Requested', 'Accepted', 'Declined', 'Completed')),
    FOREIGN KEY (learner_id) REFERENCES users(id),
    FOREIGN KEY (helper_id) REFERENCES users(id),
    FOREIGN KEY (skill_id) REFERENCES skills(id)
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporter_id INTEGER NOT NULL,
    reported_id INTEGER NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Resolved')),
    audit_hmac TEXT,  -- HMAC for chain integrity
    FOREIGN KEY (reporter_id) REFERENCES users(id),
    FOREIGN KEY (reported_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    target TEXT NOT NULL DEFAULT '',
    details_json TEXT NOT NULL DEFAULT '{}',
    prev_hmac TEXT NOT NULL DEFAULT '',
    entry_hmac TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (actor_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
    theme TEXT NOT NULL DEFAULT 'light',
    compact_layout INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_matches_learner ON matches(learner_id);
CREATE INDEX IF NOT EXISTS idx_matches_helper ON matches(helper_id);

-- RBAC catalog (IAS Track B1 retrofit). Seeded idempotently; permissions are
-- data (guide S4) and are always read from the database at check time.
INSERT OR IGNORE INTO roles (name, description) VALUES
    ('student', 'Enrolled student using peer matching for their own learning'),
    ('helper', 'Student recognised as a peer helper who can curate the skill library'),
    ('admin', 'Administrator: manages users, skills, reports and all matches'),
    ('auditor', 'Read-only security oversight: audit trail and aggregate views');

INSERT OR IGNORE INTO permissions (name, description) VALUES
    ('assessment.create', 'Create an assessment for oneself'),
    ('assessment.view_own', 'View own assessment history'),
    ('assessment.view_all', 'View all users assessment history'),
    ('skill.create', 'Add a skill to the library'),
    ('skill.view', 'View the skill library'),
    ('peer.find', 'Find peer helpers for a skill'),
    ('match.request', 'Request a peer match'),
    ('match.respond', 'Accept or decline a match as the helper'),
    ('match.complete', 'Mark an accepted match completed'),
    ('match.view_own', 'View matches involving oneself'),
    ('match.view_all', 'View all matches in the system'),
    ('report.create', 'Report a user'),
    ('report.moderate', 'Resolve user reports'),
    ('user.create', 'Create a user account'),
    ('user.manage', 'Deactivate users and assign roles'),
    ('audit.view', 'View the security audit trail'),
    ('summary.view', 'View match-count summary'),
    ('security.backup', 'Run backup and restore');

-- student: core self-service permissions
INSERT OR IGNORE INTO role_permissions (role_name, permission_name) VALUES
    ('student', 'assessment.create'),
    ('student', 'assessment.view_own'),
    ('student', 'skill.view'),
    ('student', 'peer.find'),
    ('student', 'match.request'),
    ('student', 'match.respond'),
    ('student', 'match.complete'),
    ('student', 'match.view_own'),
    ('student', 'report.create'),
    ('student', 'summary.view');

-- helper: student permissions plus curating the skill library
INSERT OR IGNORE INTO role_permissions (role_name, permission_name) VALUES
    ('helper', 'assessment.create'),
    ('helper', 'assessment.view_own'),
    ('helper', 'skill.create'),
    ('helper', 'skill.view'),
    ('helper', 'peer.find'),
    ('helper', 'match.request'),
    ('helper', 'match.respond'),
    ('helper', 'match.complete'),
    ('helper', 'match.view_own'),
    ('helper', 'report.create'),
    ('helper', 'summary.view');

-- admin: everything except the audit trail (auditor independence)
INSERT OR IGNORE INTO role_permissions (role_name, permission_name) VALUES
    ('admin', 'assessment.create'),
    ('admin', 'assessment.view_own'),
    ('admin', 'assessment.view_all'),
    ('admin', 'skill.create'),
    ('admin', 'skill.view'),
    ('admin', 'peer.find'),
    ('admin', 'match.request'),
    ('admin', 'match.respond'),
    ('admin', 'match.complete'),
    ('admin', 'match.view_own'),
    ('admin', 'match.view_all'),
    ('admin', 'report.create'),
    ('admin', 'report.moderate'),
    ('admin', 'user.create'),
    ('admin', 'user.manage'),
    ('admin', 'summary.view'),
    ('admin', 'security.backup');

-- auditor: read-only oversight, including the audit trail
INSERT OR IGNORE INTO role_permissions (role_name, permission_name) VALUES
    ('auditor', 'skill.view'),
    ('auditor', 'assessment.view_all'),
    ('auditor', 'match.view_all'),
    ('auditor', 'summary.view'),
    ('auditor', 'audit.view');
