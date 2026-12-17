"""Initial PostgreSQL 18 + pgvector schema, ACID triggers, RLS policies, and style presets.

Revision ID: 0001_initial_pg18
Revises:
Create Date: 2026-12-16
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

from chronodocs.config import get_db_settings

revision: str = "0001_initial_pg18"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_SCHEMA_AND_RLS_SQL = """
-- ============================================================================
-- 0. Schema Hardening & Extensions (PostgreSQL 18)
-- ============================================================================
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE EXTENSION IF NOT EXISTS vector;

ALTER ROLE chronodocs_auth   SET statement_timeout = '5s';
ALTER ROLE chronodocs_auth   SET lock_timeout = '3s';
ALTER ROLE chronodocs_auth   SET idle_in_transaction_session_timeout = '10s';

ALTER ROLE chronodocs_app    SET statement_timeout = '10s';
ALTER ROLE chronodocs_app    SET lock_timeout = '3s';
ALTER ROLE chronodocs_app    SET idle_in_transaction_session_timeout = '15s';

ALTER ROLE chronodocs_worker SET statement_timeout = '60s';
ALTER ROLE chronodocs_worker SET lock_timeout = '5s';
ALTER ROLE chronodocs_worker SET idle_in_transaction_session_timeout = '30s';

-- ============================================================================
-- 1. Auth & Users (GitHub OAuth 2.0 + Google OIDC)
-- ============================================================================
CREATE TABLE users (
    id              uuid PRIMARY KEY DEFAULT uuidv7(),
    email           text NOT NULL UNIQUE
                    CHECK (char_length(email) BETWEEN 3 AND 320 AND email = lower(email)),
    email_verified  boolean NOT NULL DEFAULT false,
    name            text CHECK (name IS NULL OR char_length(name) <= 120),
    avatar_url      text CHECK (avatar_url IS NULL OR (char_length(avatar_url) <= 2048 AND avatar_url ~ '^https://')),
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE oauth_accounts (
    id                      uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id                 uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider                text NOT NULL CHECK (provider IN ('github', 'google')),
    provider_account_id     text NOT NULL CHECK (char_length(provider_account_id) BETWEEN 1 AND 255),
    provider_email          text CHECK (
                                provider_email IS NULL
                                OR (char_length(provider_email) BETWEEN 3 AND 320 AND provider_email = lower(provider_email))
                            ),
    provider_email_verified boolean NOT NULL DEFAULT false,
    scopes                  text CHECK (scopes IS NULL OR char_length(scopes) <= 1024),
    encrypted_access_token  text CHECK (encrypted_access_token IS NULL OR char_length(encrypted_access_token) <= 4096),
    token_expires_at        timestamptz,
    updated_at              timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider, provider_account_id),
    UNIQUE (user_id, provider)
);

CREATE TABLE oauth_states (
    state_hash      text PRIMARY KEY CHECK (state_hash ~ '^[0-9a-f]{64}$'),
    provider        text NOT NULL CHECK (provider IN ('github', 'google')),
    code_verifier   text NOT NULL CHECK (char_length(code_verifier) BETWEEN 43 AND 128),
    nonce           text CHECK (nonce IS NULL OR char_length(nonce) BETWEEN 16 AND 255),
    redirect_path   text NOT NULL DEFAULT '/'
                    CHECK (char_length(redirect_path) <= 512 AND (redirect_path = '/' OR redirect_path ~ '^/[^/\\\\]')),
    expires_at      timestamptz NOT NULL,
    CHECK (provider <> 'google' OR nonce IS NOT NULL)
);

CREATE TABLE user_sessions (
    id              uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id         uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash      text NOT NULL UNIQUE CHECK (token_hash ~ '^[0-9a-f]{64}$'),
    expires_at      timestamptz NOT NULL,
    created_at      timestamptz NOT NULL DEFAULT now()
);

-- ============================================================================
-- 2. Style Templates (3 System Presets + User Custom Uploads)
-- ============================================================================
CREATE TABLE style_templates (
    id                      uuid PRIMARY KEY DEFAULT uuidv7(),
    created_by_user_id      uuid REFERENCES users(id) ON DELETE CASCADE,
    kind                    text NOT NULL CHECK (kind IN ('default', 'google', 'meta', 'custom')),
    name                    text NOT NULL CHECK (char_length(btrim(name)) BETWEEN 1 AND 120),
    instructions_markdown   text NOT NULL CHECK (char_length(instructions_markdown) BETWEEN 1 AND 32768),
    is_system               boolean NOT NULL DEFAULT false,
    created_at              timestamptz NOT NULL DEFAULT now(),
    CHECK (
        (is_system = true  AND created_by_user_id IS NULL     AND kind IN ('default', 'google', 'meta')) OR
        (is_system = false AND created_by_user_id IS NOT NULL AND kind = 'custom')
    )
);

CREATE UNIQUE INDEX uq_style_templates_system_kind
    ON style_templates (kind)
    WHERE is_system = true;

-- ============================================================================
-- 3. Projects, Team Memberships, Invites & Monthly Deletion Ledger
-- ============================================================================
CREATE TABLE projects (
    id                  uuid PRIMARY KEY DEFAULT uuidv7(),
    owner_id            uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    style_template_id   uuid NOT NULL REFERENCES style_templates(id) ON DELETE RESTRICT,
    name                text NOT NULL CHECK (char_length(btrim(name)) BETWEEN 1 AND 120),
    repo_full_name      text NOT NULL
                        CHECK (
                            repo_full_name ~ '^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$'
                            AND repo_full_name NOT LIKE '%..%'
                        ),
    default_branch      text NOT NULL DEFAULT 'main'
                        CHECK (
                            char_length(default_branch) BETWEEN 1 AND 255
                            AND default_branch !~ '^-'
                            AND default_branch !~ '[\\s~^:?*\\[\\\\]'
                            AND default_branch NOT LIKE '%..%'
                        ),
    ai_update_mode      text NOT NULL CHECK (ai_update_mode IN ('auto_apply', 'require_approval')),
    last_synced_sha     text CHECK (last_synced_sha IS NULL OR last_synced_sha ~ '^[0-9a-f]{40,64}$'),
    status              text NOT NULL DEFAULT 'building' CHECK (status IN ('building', 'ready', 'failed')),
    created_at          timestamptz NOT NULL DEFAULT now(),
    updated_at          timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE project_members (
    project_id  uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role        text NOT NULL CHECK (role IN ('owner', 'editor', 'viewer')),
    joined_at   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (project_id, user_id)
);

CREATE UNIQUE INDEX uq_project_single_owner
    ON project_members (project_id)
    WHERE role = 'owner';

CREATE INDEX ix_project_members_user_id
    ON project_members (user_id);

CREATE TABLE project_invites (
    id                  uuid PRIMARY KEY DEFAULT uuidv7(),
    project_id          uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    created_by_user_id  uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    invited_email       text CHECK (
                            invited_email IS NULL
                            OR (char_length(invited_email) BETWEEN 3 AND 320 AND invited_email = lower(invited_email))
                        ),
    assigned_role       text NOT NULL CHECK (assigned_role IN ('editor', 'viewer')),
    code_hash           text NOT NULL UNIQUE CHECK (code_hash ~ '^[0-9a-f]{64}$'),
    expires_at          timestamptz NOT NULL,
    redeemed_by_user_id uuid REFERENCES users(id) ON DELETE SET NULL,
    redeemed_at         timestamptz,
    revoked_at          timestamptz,
    created_at          timestamptz NOT NULL DEFAULT now(),
    CHECK (expires_at > created_at AND expires_at <= created_at + interval '14 days')
);

CREATE TABLE quota_events (
    id              uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id         uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id      uuid REFERENCES projects(id) ON DELETE SET NULL,
    repo_full_name  text NOT NULL CHECK (char_length(repo_full_name) <= 201),
    event_type      text NOT NULL CHECK (event_type IN ('project_delete')),
    created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_quota_events_user_month
    ON quota_events (user_id, event_type, created_at DESC);

-- ============================================================================
-- 4. Documents, Vectorized Sections & Merged-PR Sync Revisions
-- ============================================================================
CREATE TABLE documents (
    id          uuid PRIMARY KEY DEFAULT uuidv7(),
    project_id  uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    slug        text NOT NULL
                CHECK (slug ~ '^[a-z0-9][a-z0-9/_-]{0,199}$' AND slug NOT LIKE '%..%'),
    title       text NOT NULL CHECK (char_length(btrim(title)) BETWEEN 1 AND 255),
    sort_order  int NOT NULL DEFAULT 0,
    updated_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (project_id, slug),
    UNIQUE (id, project_id)
);

CREATE TABLE document_sections (
    id                  uuid PRIMARY KEY DEFAULT uuidv7(),
    document_id         uuid NOT NULL,
    project_id          uuid NOT NULL,
    heading_path        text NOT NULL CHECK (char_length(heading_path) BETWEEN 1 AND 512),
    position            int NOT NULL CHECK (position >= 0),
    content_markdown    text NOT NULL CHECK (char_length(content_markdown) <= 200000),
    content_hash        text NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    version             int NOT NULL DEFAULT 1 CHECK (version >= 1),
    code_identifiers    text[] NOT NULL DEFAULT '{}' CHECK (cardinality(code_identifiers) <= 500),
    embedding           vector(768),
    updated_at          timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (document_id, project_id)
        REFERENCES documents (id, project_id) ON DELETE CASCADE
);

CREATE INDEX ix_doc_sections_project_id ON document_sections (project_id);
CREATE INDEX ix_doc_sections_identifiers_gin ON document_sections USING gin (code_identifiers);
CREATE INDEX ix_doc_sections_embedding_hnsw
    ON document_sections USING hnsw (embedding vector_cosine_ops);

CREATE TABLE pr_sync_jobs (
    id                  uuid PRIMARY KEY DEFAULT uuidv7(),
    project_id          uuid NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    pr_number           int NOT NULL CHECK (pr_number > 0),
    merge_commit_sha    text NOT NULL CHECK (merge_commit_sha ~ '^[0-9a-f]{40,64}$'),
    status              text NOT NULL DEFAULT 'queued'
                        CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    locked_until        timestamptz,
    created_at          timestamptz NOT NULL DEFAULT now(),
    UNIQUE (project_id, merge_commit_sha)
);

CREATE INDEX ix_pr_sync_jobs_queue
    ON pr_sync_jobs (status, locked_until, created_at)
    WHERE status IN ('queued', 'running');

CREATE TABLE section_revisions (
    id                  uuid PRIMARY KEY DEFAULT uuidv7(),
    section_id          uuid NOT NULL REFERENCES document_sections(id) ON DELETE CASCADE,
    sync_job_id         uuid REFERENCES pr_sync_jobs(id) ON DELETE SET NULL,
    edited_by_user_id   uuid REFERENCES users(id) ON DELETE SET NULL,
    source              text NOT NULL CHECK (source IN ('ai', 'user')),
    status              text NOT NULL CHECK (status IN ('applied', 'pending_review', 'rejected')),
    base_content_hash   text NOT NULL CHECK (base_content_hash ~ '^[0-9a-f]{64}$'),
    proposed_markdown   text NOT NULL CHECK (char_length(proposed_markdown) <= 200000),
    created_at          timestamptz NOT NULL DEFAULT now(),
    CHECK (
        (source = 'ai'   AND edited_by_user_id IS NULL) OR
        (source = 'user' AND sync_job_id IS NULL AND status = 'applied')
    )
);

-- ============================================================================
-- 5. ACID & Integrity Triggers
-- ============================================================================
CREATE OR REPLACE FUNCTION enforce_max_two_project_slots()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
DECLARE
    active_slots int;
BEGIN
    PERFORM 1 FROM public.users WHERE id = NEW.user_id FOR UPDATE;

    SELECT COUNT(*) INTO active_slots
    FROM public.project_members
    WHERE user_id = NEW.user_id;

    IF active_slots >= 2 THEN
        RAISE EXCEPTION 'User % already occupies 2 active project slots', NEW.user_id
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_enforce_two_project_slots
BEFORE INSERT ON project_members
FOR EACH ROW EXECUTE FUNCTION enforce_max_two_project_slots();

CREATE OR REPLACE FUNCTION guard_project_member_update()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    IF NEW.project_id IS DISTINCT FROM OLD.project_id
       OR NEW.user_id IS DISTINCT FROM OLD.user_id
       OR NEW.joined_at IS DISTINCT FROM OLD.joined_at THEN
        RAISE EXCEPTION 'Only role may be updated on project_members'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_guard_project_member_update
BEFORE UPDATE ON project_members
FOR EACH ROW EXECUTE FUNCTION guard_project_member_update();

CREATE OR REPLACE FUNCTION auto_enroll_project_owner()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
BEGIN
    INSERT INTO public.project_members (project_id, user_id, role)
    VALUES (NEW.id, NEW.owner_id, 'owner');
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_auto_enroll_project_owner
AFTER INSERT ON projects
FOR EACH ROW EXECUTE FUNCTION auto_enroll_project_owner();

CREATE OR REPLACE FUNCTION prevent_project_identity_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    IF NEW.owner_id IS DISTINCT FROM OLD.owner_id THEN
        RAISE EXCEPTION 'Project owner_id is immutable'
            USING ERRCODE = 'insufficient_privilege';
    END IF;

    IF NEW.repo_full_name IS DISTINCT FROM OLD.repo_full_name THEN
        RAISE EXCEPTION 'Project repo_full_name is immutable; delete and recreate the project instead'
            USING ERRCODE = 'insufficient_privilege';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_prevent_project_identity_mutation
BEFORE UPDATE ON projects
FOR EACH ROW EXECUTE FUNCTION prevent_project_identity_mutation();

CREATE OR REPLACE FUNCTION enforce_monthly_deletion_limit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
DECLARE
    deletes_this_month int;
BEGIN
    PERFORM 1 FROM public.users WHERE id = OLD.owner_id FOR UPDATE;

    SELECT COUNT(*) INTO deletes_this_month
    FROM public.quota_events
    WHERE user_id = OLD.owner_id
      AND event_type = 'project_delete'
      AND created_at >= date_trunc('month', now(), 'UTC');

    IF deletes_this_month >= 2 THEN
        RAISE EXCEPTION 'Monthly project deletion limit (2 per month) reached for user %', OLD.owner_id
            USING ERRCODE = 'check_violation';
    END IF;

    INSERT INTO public.quota_events (user_id, project_id, repo_full_name, event_type)
    VALUES (OLD.owner_id, NULL, OLD.repo_full_name, 'project_delete');

    RETURN OLD;
END;
$$;

CREATE TRIGGER trg_enforce_monthly_deletion_limit
BEFORE DELETE ON projects
FOR EACH ROW EXECUTE FUNCTION enforce_monthly_deletion_limit();

CREATE OR REPLACE FUNCTION guard_section_revision_update()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    -- Allow FK ON DELETE SET NULL cleanup of actor/job references outside chronodocs_app
    IF CURRENT_USER <> 'chronodocs_app'
       AND NEW.section_id IS NOT DISTINCT FROM OLD.section_id
       AND NEW.source IS NOT DISTINCT FROM OLD.source
       AND NEW.status IS NOT DISTINCT FROM OLD.status
       AND NEW.base_content_hash IS NOT DISTINCT FROM OLD.base_content_hash
       AND NEW.proposed_markdown IS NOT DISTINCT FROM OLD.proposed_markdown
       AND NEW.created_at IS NOT DISTINCT FROM OLD.created_at
       AND (NEW.edited_by_user_id IS NULL OR NEW.edited_by_user_id IS NOT DISTINCT FROM OLD.edited_by_user_id)
       AND (NEW.sync_job_id IS NULL OR NEW.sync_job_id IS NOT DISTINCT FROM OLD.sync_job_id) THEN
        RETURN NEW;
    END IF;

    IF OLD.source <> 'ai' OR OLD.status <> 'pending_review' THEN
        RAISE EXCEPTION 'Applied, rejected, or user-authored revisions are immutable'
            USING ERRCODE = 'insufficient_privilege';
    END IF;

    IF NEW.section_id IS DISTINCT FROM OLD.section_id
       OR NEW.sync_job_id IS DISTINCT FROM OLD.sync_job_id
       OR NEW.edited_by_user_id IS DISTINCT FROM OLD.edited_by_user_id
       OR NEW.source IS DISTINCT FROM OLD.source
       OR NEW.base_content_hash IS DISTINCT FROM OLD.base_content_hash
       OR NEW.proposed_markdown IS DISTINCT FROM OLD.proposed_markdown
       OR NEW.created_at IS DISTINCT FROM OLD.created_at
       OR NEW.status NOT IN ('applied', 'rejected') THEN
        RAISE EXCEPTION 'Only status transitions to applied or rejected are allowed on pending AI revisions'
            USING ERRCODE = 'insufficient_privilege';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_guard_section_revision_update
BEFORE UPDATE ON section_revisions
FOR EACH ROW EXECUTE FUNCTION guard_section_revision_update();

CREATE OR REPLACE FUNCTION guard_project_invite_update()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    IF CURRENT_USER = 'chronodocs_app' THEN
        IF OLD.redeemed_at IS NOT NULL OR OLD.revoked_at IS NOT NULL THEN
            RAISE EXCEPTION 'Redeemed or already-revoked invites cannot be modified'
                USING ERRCODE = 'insufficient_privilege';
        END IF;

        IF NEW.project_id IS DISTINCT FROM OLD.project_id
           OR NEW.created_by_user_id IS DISTINCT FROM OLD.created_by_user_id
           OR NEW.invited_email IS DISTINCT FROM OLD.invited_email
           OR NEW.assigned_role IS DISTINCT FROM OLD.assigned_role
           OR NEW.code_hash IS DISTINCT FROM OLD.code_hash
           OR NEW.expires_at IS DISTINCT FROM OLD.expires_at
           OR NEW.redeemed_by_user_id IS DISTINCT FROM OLD.redeemed_by_user_id
           OR NEW.redeemed_at IS DISTINCT FROM OLD.redeemed_at
           OR NEW.created_at IS DISTINCT FROM OLD.created_at
           OR NEW.revoked_at IS NULL THEN
            RAISE EXCEPTION 'Project owners may only set revoked_at on active invites'
                USING ERRCODE = 'insufficient_privilege';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_guard_project_invite_update
BEFORE UPDATE ON project_invites
FOR EACH ROW EXECUTE FUNCTION guard_project_invite_update();

CREATE OR REPLACE FUNCTION prevent_cross_project_move()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
    IF NEW.project_id IS DISTINCT FROM OLD.project_id THEN
        RAISE EXCEPTION 'Moving documents or sections across projects is forbidden'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_prevent_document_project_move
BEFORE UPDATE ON documents
FOR EACH ROW EXECUTE FUNCTION prevent_cross_project_move();

CREATE TRIGGER trg_prevent_section_project_move
BEFORE UPDATE ON document_sections
FOR EACH ROW EXECUTE FUNCTION prevent_cross_project_move();

-- ============================================================================
-- 6. Hardened RLS Helpers & Row-Level Security Policies on ALL 13 Tables
-- ============================================================================
CREATE OR REPLACE FUNCTION app_current_user_id()
RETURNS uuid
LANGUAGE sql
STABLE
SET search_path = pg_catalog, public
AS $$
    SELECT NULLIF(current_setting('app.current_user_id', true), '')::uuid;
$$;

CREATE OR REPLACE FUNCTION user_project_role(p_project_id uuid)
RETURNS text
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
    SELECT role
    FROM public.project_members
    WHERE project_id = p_project_id
      AND user_id = public.app_current_user_id();
$$;

CREATE OR REPLACE FUNCTION shares_project_with(p_other_user_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.project_members pm_self
        JOIN public.project_members pm_other
          ON pm_self.project_id = pm_other.project_id
        WHERE pm_self.user_id = public.app_current_user_id()
          AND pm_other.user_id = p_other_user_id
    );
$$;

CREATE OR REPLACE FUNCTION can_use_style_template(p_template_id uuid, p_owner_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.style_templates st
        WHERE st.id = p_template_id
          AND (st.is_system = true OR st.created_by_user_id = p_owner_id)
    );
$$;

ALTER TABLE users             ENABLE ROW LEVEL SECURITY;
ALTER TABLE oauth_accounts    ENABLE ROW LEVEL SECURITY;
ALTER TABLE oauth_states      ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_sessions     ENABLE ROW LEVEL SECURITY;
ALTER TABLE style_templates   ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects          ENABLE ROW LEVEL SECURITY;
ALTER TABLE project_members   ENABLE ROW LEVEL SECURITY;
ALTER TABLE project_invites   ENABLE ROW LEVEL SECURITY;
ALTER TABLE quota_events      ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents         ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_sections ENABLE ROW LEVEL SECURITY;
ALTER TABLE pr_sync_jobs      ENABLE ROW LEVEL SECURITY;
ALTER TABLE section_revisions ENABLE ROW LEVEL SECURITY;

-- 6A. chronodocs_auth policies
CREATE POLICY auth_users_all ON users TO chronodocs_auth USING (true) WITH CHECK (true);
CREATE POLICY auth_oauth_accounts_all ON oauth_accounts TO chronodocs_auth USING (true) WITH CHECK (true);
CREATE POLICY auth_oauth_states_all ON oauth_states TO chronodocs_auth USING (true) WITH CHECK (true);
CREATE POLICY auth_user_sessions_all ON user_sessions TO chronodocs_auth USING (true) WITH CHECK (true);

-- 6B. chronodocs_app policies
CREATE POLICY app_users_select ON users
    FOR SELECT TO chronodocs_app USING (id = app_current_user_id() OR shares_project_with(id));

CREATE POLICY app_users_update ON users
    FOR UPDATE TO chronodocs_app USING (id = app_current_user_id())
    WITH CHECK (id = app_current_user_id());

CREATE POLICY app_oauth_accounts_select ON oauth_accounts
    FOR SELECT TO chronodocs_app USING (user_id = app_current_user_id());

CREATE POLICY app_oauth_accounts_delete ON oauth_accounts
    FOR DELETE TO chronodocs_app USING (user_id = app_current_user_id());

CREATE POLICY app_quota_events_select ON quota_events
    FOR SELECT TO chronodocs_app USING (user_id = app_current_user_id());

CREATE POLICY app_style_templates_select ON style_templates
    FOR SELECT TO chronodocs_app USING (
        is_system = true
        OR created_by_user_id = app_current_user_id()
        OR EXISTS (
            SELECT 1 FROM projects p
            WHERE p.style_template_id = style_templates.id
              AND user_project_role(p.id) IS NOT NULL
        )
    );

CREATE POLICY app_style_templates_insert ON style_templates
    FOR INSERT TO chronodocs_app WITH CHECK (
        is_system = false AND created_by_user_id = app_current_user_id()
    );

CREATE POLICY app_style_templates_update ON style_templates
    FOR UPDATE TO chronodocs_app USING (is_system = false AND created_by_user_id = app_current_user_id())
    WITH CHECK (is_system = false AND created_by_user_id = app_current_user_id());

CREATE POLICY app_style_templates_delete ON style_templates
    FOR DELETE TO chronodocs_app USING (is_system = false AND created_by_user_id = app_current_user_id());

CREATE POLICY app_projects_select ON projects
    FOR SELECT TO chronodocs_app USING (
        owner_id = app_current_user_id()
        OR user_project_role(id) IS NOT NULL
    );

CREATE POLICY app_projects_insert ON projects
    FOR INSERT TO chronodocs_app WITH CHECK (
        owner_id = app_current_user_id()
        AND can_use_style_template(style_template_id, owner_id)
    );

CREATE POLICY app_projects_update ON projects
    FOR UPDATE TO chronodocs_app USING (user_project_role(id) = 'owner')
    WITH CHECK (
        owner_id = app_current_user_id()
        AND user_project_role(id) = 'owner'
        AND can_use_style_template(style_template_id, owner_id)
    );

CREATE POLICY app_projects_delete ON projects
    FOR DELETE TO chronodocs_app USING (owner_id = app_current_user_id() AND user_project_role(id) = 'owner');

CREATE POLICY app_project_members_select ON project_members
    FOR SELECT TO chronodocs_app USING (user_project_role(project_id) IS NOT NULL);

CREATE POLICY app_project_members_update ON project_members
    FOR UPDATE TO chronodocs_app USING (user_project_role(project_id) = 'owner' AND role <> 'owner')
    WITH CHECK (user_project_role(project_id) = 'owner' AND role IN ('editor', 'viewer'));

CREATE POLICY app_project_members_delete ON project_members
    FOR DELETE TO chronodocs_app USING (
        (user_project_role(project_id) = 'owner' AND user_id <> app_current_user_id())
        OR (user_id = app_current_user_id() AND role <> 'owner')
    );

CREATE POLICY app_project_invites_select ON project_invites
    FOR SELECT TO chronodocs_app USING (user_project_role(project_id) = 'owner');

CREATE POLICY app_project_invites_insert ON project_invites
    FOR INSERT TO chronodocs_app WITH CHECK (
        user_project_role(project_id) = 'owner'
        AND created_by_user_id = app_current_user_id()
        AND redeemed_by_user_id IS NULL
        AND redeemed_at IS NULL
        AND revoked_at IS NULL
    );

CREATE POLICY app_project_invites_update ON project_invites
    FOR UPDATE TO chronodocs_app USING (user_project_role(project_id) = 'owner')
    WITH CHECK (user_project_role(project_id) = 'owner');

CREATE POLICY app_documents_select ON documents
    FOR SELECT TO chronodocs_app USING (user_project_role(project_id) IS NOT NULL);

CREATE POLICY app_documents_insert ON documents
    FOR INSERT TO chronodocs_app WITH CHECK (user_project_role(project_id) IN ('owner', 'editor'));

CREATE POLICY app_documents_update ON documents
    FOR UPDATE TO chronodocs_app USING (user_project_role(project_id) IN ('owner', 'editor'))
    WITH CHECK (user_project_role(project_id) IN ('owner', 'editor'));

CREATE POLICY app_documents_delete ON documents
    FOR DELETE TO chronodocs_app USING (user_project_role(project_id) IN ('owner', 'editor'));

CREATE POLICY app_doc_sections_select ON document_sections
    FOR SELECT TO chronodocs_app USING (user_project_role(project_id) IS NOT NULL);

CREATE POLICY app_doc_sections_insert ON document_sections
    FOR INSERT TO chronodocs_app WITH CHECK (user_project_role(project_id) IN ('owner', 'editor'));

CREATE POLICY app_doc_sections_update ON document_sections
    FOR UPDATE TO chronodocs_app USING (user_project_role(project_id) IN ('owner', 'editor'))
    WITH CHECK (user_project_role(project_id) IN ('owner', 'editor'));

CREATE POLICY app_doc_sections_delete ON document_sections
    FOR DELETE TO chronodocs_app USING (user_project_role(project_id) IN ('owner', 'editor'));

CREATE POLICY app_pr_sync_jobs_select ON pr_sync_jobs
    FOR SELECT TO chronodocs_app USING (user_project_role(project_id) IS NOT NULL);

CREATE POLICY app_section_revisions_select ON section_revisions
    FOR SELECT TO chronodocs_app USING (
        EXISTS (
            SELECT 1 FROM document_sections ds
            WHERE ds.id = section_revisions.section_id
              AND user_project_role(ds.project_id) IS NOT NULL
        )
    );

CREATE POLICY app_section_revisions_insert ON section_revisions
    FOR INSERT TO chronodocs_app WITH CHECK (
        source = 'user'
        AND edited_by_user_id = app_current_user_id()
        AND sync_job_id IS NULL
        AND status = 'applied'
        AND EXISTS (
            SELECT 1 FROM document_sections ds
            WHERE ds.id = section_revisions.section_id
              AND user_project_role(ds.project_id) IN ('owner', 'editor')
        )
    );

CREATE POLICY app_section_revisions_update ON section_revisions
    FOR UPDATE TO chronodocs_app USING (
        source = 'ai'
        AND status = 'pending_review'
        AND EXISTS (
            SELECT 1 FROM document_sections ds
            WHERE ds.id = section_revisions.section_id
              AND user_project_role(ds.project_id) IN ('owner', 'editor')
        )
    )
    WITH CHECK (
        source = 'ai'
        AND status IN ('applied', 'rejected')
        AND EXISTS (
            SELECT 1 FROM document_sections ds
            WHERE ds.id = section_revisions.section_id
              AND user_project_role(ds.project_id) IN ('owner', 'editor')
        )
    );

-- 6C. chronodocs_worker policies
CREATE POLICY worker_projects_select ON projects FOR SELECT TO chronodocs_worker USING (true);
CREATE POLICY worker_projects_update ON projects FOR UPDATE TO chronodocs_worker USING (true) WITH CHECK (true);
CREATE POLICY worker_templates_select ON style_templates FOR SELECT TO chronodocs_worker USING (true);
CREATE POLICY worker_documents_all ON documents FOR ALL TO chronodocs_worker USING (true) WITH CHECK (true);
CREATE POLICY worker_doc_sections_all ON document_sections FOR ALL TO chronodocs_worker USING (true) WITH CHECK (true);
CREATE POLICY worker_pr_sync_jobs_all ON pr_sync_jobs FOR ALL TO chronodocs_worker USING (true) WITH CHECK (true);
CREATE POLICY worker_revisions_select ON section_revisions FOR SELECT TO chronodocs_worker USING (true);
CREATE POLICY worker_revisions_insert ON section_revisions
    FOR INSERT TO chronodocs_worker WITH CHECK (source = 'ai' AND sync_job_id IS NOT NULL AND edited_by_user_id IS NULL);

-- ============================================================================
-- 7. Hardened Invite Redemption RPC & Minimal Privilege Grants
-- ============================================================================
CREATE OR REPLACE FUNCTION redeem_project_invite(p_code_hash text)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
DECLARE
    v_user_id       uuid := public.app_current_user_id();
    v_invite        public.project_invites%ROWTYPE;
    v_email_matches boolean;
BEGIN
    IF v_user_id IS NULL THEN
        RAISE EXCEPTION 'Authentication required'
            USING ERRCODE = 'insufficient_privilege';
    END IF;

    IF p_code_hash IS NULL OR p_code_hash !~ '^[0-9a-f]{64}$' THEN
        RAISE EXCEPTION 'Invalid or expired invite code'
            USING ERRCODE = 'invalid_parameter_value';
    END IF;

    SELECT * INTO v_invite
    FROM public.project_invites
    WHERE code_hash = p_code_hash
    FOR UPDATE;

    IF NOT FOUND OR v_invite.revoked_at IS NOT NULL OR v_invite.redeemed_at IS NOT NULL OR v_invite.expires_at <= now() THEN
        RAISE EXCEPTION 'Invalid or expired invite code'
            USING ERRCODE = 'invalid_parameter_value';
    END IF;

    IF v_invite.invited_email IS NOT NULL THEN
        SELECT EXISTS (
            SELECT 1 FROM public.users u
            WHERE u.id = v_user_id
              AND u.email_verified = true
              AND u.email = v_invite.invited_email
            UNION ALL
            SELECT 1 FROM public.oauth_accounts oa
            WHERE oa.user_id = v_user_id
              AND oa.provider_email_verified = true
              AND oa.provider_email = v_invite.invited_email
        ) INTO v_email_matches;

        IF NOT v_email_matches THEN
            RAISE EXCEPTION 'This invite code was issued to a different verified email address'
                USING ERRCODE = 'insufficient_privilege';
        END IF;
    END IF;

    IF EXISTS (
        SELECT 1 FROM public.project_members
        WHERE project_id = v_invite.project_id
          AND user_id = v_user_id
    ) THEN
        RAISE EXCEPTION 'You are already a member of this project'
            USING ERRCODE = 'unique_violation';
    END IF;

    INSERT INTO public.project_members (project_id, user_id, role)
    VALUES (v_invite.project_id, v_user_id, v_invite.assigned_role);

    UPDATE public.project_invites
    SET redeemed_by_user_id = v_user_id,
        redeemed_at = now()
    WHERE id = v_invite.id;

    RETURN v_invite.project_id;
END;
$$;

REVOKE ALL ON FUNCTION
    enforce_max_two_project_slots(),
    guard_project_member_update(),
    auto_enroll_project_owner(),
    prevent_project_identity_mutation(),
    enforce_monthly_deletion_limit(),
    guard_section_revision_update(),
    guard_project_invite_update(),
    prevent_cross_project_move(),
    app_current_user_id(),
    user_project_role(uuid),
    shares_project_with(uuid),
    can_use_style_template(uuid, uuid),
    redeem_project_invite(text)
FROM PUBLIC;

GRANT USAGE ON SCHEMA public TO chronodocs_auth, chronodocs_app, chronodocs_worker;

GRANT SELECT, INSERT, UPDATE, DELETE ON users, oauth_accounts, oauth_states, user_sessions TO chronodocs_auth;

GRANT SELECT (id, email, email_verified, name, avatar_url, created_at) ON users TO chronodocs_app;
GRANT UPDATE (name, avatar_url) ON users TO chronodocs_app;
GRANT SELECT (id, user_id, provider, provider_email, provider_email_verified, scopes, token_expires_at, updated_at),
      DELETE ON oauth_accounts TO chronodocs_app;
GRANT SELECT ON quota_events, pr_sync_jobs TO chronodocs_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON style_templates, projects, documents, document_sections TO chronodocs_app;
GRANT SELECT, DELETE ON project_members TO chronodocs_app;
GRANT UPDATE (role) ON project_members TO chronodocs_app;
GRANT SELECT, INSERT, UPDATE ON project_invites, section_revisions TO chronodocs_app;

GRANT EXECUTE ON FUNCTION
    app_current_user_id(),
    user_project_role(uuid),
    shares_project_with(uuid),
    can_use_style_template(uuid, uuid),
    redeem_project_invite(text)
TO chronodocs_app;

GRANT SELECT ON projects, style_templates TO chronodocs_worker;
GRANT UPDATE (last_synced_sha, status, updated_at) ON projects TO chronodocs_worker;
GRANT SELECT, INSERT, UPDATE, DELETE ON documents, document_sections TO chronodocs_worker;
GRANT SELECT, INSERT, UPDATE ON pr_sync_jobs TO chronodocs_worker;
GRANT SELECT, INSERT ON section_revisions TO chronodocs_worker;

-- ============================================================================
-- 8. Seed 3 Built-In System Style Templates (Default, Google, Meta)
-- ============================================================================
INSERT INTO style_templates (created_by_user_id, kind, name, instructions_markdown, is_system)
VALUES
    (
        NULL,
        'default',
        'ChronoDocs Default',
        '# ChronoDocs Default Style\n- Lead with a concise summary.\n- Document public APIs, parameters, return values, and runnable examples.\n- Cite exact file paths and symbols.',
        true
    ),
    (
        NULL,
        'google',
        'Google Developer Docs Style',
        '# Google Developer Docs Style\n- Use active voice, present tense, and second person ("you").\n- Format code identifiers, flags, and file paths in backticks.\n- Prefer task-oriented headings and scannable tables.',
        true
    ),
    (
        NULL,
        'meta',
        'Meta Engineering Docs Style',
        '# Meta Engineering Docs Style\n- Prioritize concise conceptual overviews followed by progressive examples.\n- Call out invariants, caveats, and migration notes explicitly.\n- Keep API reference signatures crisp and structured.',
        true
    )
ON CONFLICT DO NOTHING;
"""


def _ensure_role(conn: sa.Connection, role_name: str, password: str) -> None:
    exists = conn.execute(
        sa.text("SELECT 1 FROM pg_roles WHERE rolname = :role_name"),
        {"role_name": role_name},
    ).scalar_one_or_none()
    if exists is None:
        ddl = conn.execute(
            sa.text(
                "SELECT format("
                "'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS', "
                "CAST(:role_name AS text), CAST(:password AS text))"
            ),
            {"role_name": role_name, "password": password},
        ).scalar_one()
    else:
        ddl = conn.execute(
            sa.text(
                "SELECT format("
                "'ALTER ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS', "
                "CAST(:role_name AS text), CAST(:password AS text))"
            ),
            {"role_name": role_name, "password": password},
        ).scalar_one()
    conn.exec_driver_sql(ddl)


def upgrade() -> None:
    settings = get_db_settings()
    conn = op.get_bind()
    _ensure_role(conn, "chronodocs_auth", settings.db_auth_password)
    _ensure_role(conn, "chronodocs_app", settings.db_app_password)
    _ensure_role(conn, "chronodocs_worker", settings.db_worker_password)
    op.execute(_SCHEMA_AND_RLS_SQL)


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS
            section_revisions,
            pr_sync_jobs,
            document_sections,
            documents,
            quota_events,
            project_invites,
            project_members,
            projects,
            style_templates,
            user_sessions,
            oauth_states,
            oauth_accounts,
            users
        CASCADE;

        DROP FUNCTION IF EXISTS
            redeem_project_invite(text),
            can_use_style_template(uuid, uuid),
            shares_project_with(uuid),
            user_project_role(uuid),
            app_current_user_id(),
            prevent_cross_project_move(),
            guard_project_invite_update(),
            guard_section_revision_update(),
            enforce_monthly_deletion_limit(),
            prevent_project_identity_mutation(),
            auto_enroll_project_owner(),
            guard_project_member_update(),
            enforce_max_two_project_slots()
        CASCADE;
        """
    )
