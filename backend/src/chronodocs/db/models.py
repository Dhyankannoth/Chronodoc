from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from chronodocs.db.base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "char_length(email) BETWEEN 3 AND 320 AND email = lower(email)",
            name="email_format",
        ),
        CheckConstraint("name IS NULL OR char_length(name) <= 120", name="name_length"),
        CheckConstraint(
            "avatar_url IS NULL OR (char_length(avatar_url) <= 2048 AND avatar_url ~ '^https://')",
            name="avatar_https",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    email_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    name: Mapped[str | None] = mapped_column(Text, nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OAuthAccount(Base):
    __tablename__ = "oauth_accounts"
    __table_args__ = (
        UniqueConstraint("provider", "provider_account_id", name="uq_oauth_provider_account"),
        UniqueConstraint("user_id", "provider", name="uq_oauth_user_provider"),
        CheckConstraint("provider IN ('github', 'google')", name="provider_allowed"),
        CheckConstraint(
            "char_length(provider_account_id) BETWEEN 1 AND 255",
            name="provider_account_id_len",
        ),
        CheckConstraint(
            "provider_email IS NULL OR (char_length(provider_email) BETWEEN 3 AND 320 "
            "AND provider_email = lower(provider_email))",
            name="provider_email_format",
        ),
        CheckConstraint("scopes IS NULL OR char_length(scopes) <= 1024", name="scopes_len"),
        CheckConstraint(
            "encrypted_access_token IS NULL OR char_length(encrypted_access_token) <= 4096",
            name="token_len",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    provider_account_id: Mapped[str] = mapped_column(Text, nullable=False, deferred=True)
    provider_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_email_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    scopes: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_access_token: Mapped[str | None] = mapped_column(
        Text, nullable=True, deferred=True
    )
    token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OAuthState(Base):
    __tablename__ = "oauth_states"
    __table_args__ = (
        CheckConstraint("state_hash ~ '^[0-9a-f]{64}$'", name="state_hash_hex"),
        CheckConstraint("provider IN ('github', 'google')", name="provider_allowed"),
        CheckConstraint("char_length(code_verifier) BETWEEN 43 AND 128", name="pkce_len"),
        CheckConstraint(
            "nonce IS NULL OR char_length(nonce) BETWEEN 16 AND 255", name="nonce_len"
        ),
        CheckConstraint(
            "char_length(redirect_path) <= 512 AND (redirect_path = '/' OR redirect_path ~ '^/[^/\\\\]')",
            name="redirect_relative",
        ),
        CheckConstraint("provider <> 'google' OR nonce IS NOT NULL", name="google_nonce_required"),
    )

    state_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    code_verifier: Mapped[str] = mapped_column(Text, nullable=False)
    nonce: Mapped[str | None] = mapped_column(Text, nullable=True)
    redirect_path: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'/'"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class UserSession(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (CheckConstraint("token_hash ~ '^[0-9a-f]{64}$'", name="token_hash_hex"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class StyleTemplate(Base):
    __tablename__ = "style_templates"
    __table_args__ = (
        CheckConstraint("kind IN ('default', 'google', 'meta', 'custom')", name="kind_allowed"),
        CheckConstraint("char_length(btrim(name)) BETWEEN 1 AND 120", name="name_len"),
        CheckConstraint(
            "char_length(instructions_markdown) BETWEEN 1 AND 32768",
            name="instructions_len",
        ),
        CheckConstraint(
            "(is_system = true AND created_by_user_id IS NULL AND kind IN ('default', 'google', 'meta')) "
            "OR (is_system = false AND created_by_user_id IS NOT NULL AND kind = 'custom')",
            name="system_vs_custom",
        ),
        Index(
            "uq_style_templates_system_kind",
            "kind",
            unique=True,
            postgresql_where=text("is_system = true"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    instructions_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("char_length(btrim(name)) BETWEEN 1 AND 120", name="name_len"),
        CheckConstraint(
            "repo_full_name ~ '^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$' "
            "AND repo_full_name NOT LIKE '%..%'",
            name="repo_full_name_safe",
        ),
        CheckConstraint(
            "char_length(default_branch) BETWEEN 1 AND 255 "
            "AND default_branch !~ '^-' "
            "AND default_branch !~ '[\\s~^:?*\\[\\\\]' "
            "AND default_branch NOT LIKE '%..%'",
            name="default_branch_safe",
        ),
        CheckConstraint(
            "ai_update_mode IN ('auto_apply', 'require_approval')", name="ai_update_mode_allowed"
        ),
        CheckConstraint(
            "last_synced_sha IS NULL OR last_synced_sha ~ '^[0-9a-f]{40,64}$'",
            name="last_synced_sha_hex",
        ),
        CheckConstraint("status IN ('building', 'ready', 'failed')", name="status_allowed"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    style_template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("style_templates.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    repo_full_name: Mapped[str] = mapped_column(Text, nullable=False)
    default_branch: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'main'"))
    ai_update_mode: Mapped[str] = mapped_column(Text, nullable=False)
    last_synced_sha: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'building'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        CheckConstraint("role IN ('owner', 'editor', 'viewer')", name="role_allowed"),
        Index(
            "uq_project_single_owner",
            "project_id",
            unique=True,
            postgresql_where=text("role = 'owner'"),
        ),
        Index("ix_project_members_user_id", "user_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(Text, nullable=False)
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ProjectInvite(Base):
    __tablename__ = "project_invites"
    __table_args__ = (
        CheckConstraint(
            "invited_email IS NULL OR (char_length(invited_email) BETWEEN 3 AND 320 "
            "AND invited_email = lower(invited_email))",
            name="invited_email_format",
        ),
        CheckConstraint("assigned_role IN ('editor', 'viewer')", name="assigned_role_allowed"),
        CheckConstraint("code_hash ~ '^[0-9a-f]{64}$'", name="code_hash_hex"),
        CheckConstraint(
            "expires_at > created_at AND expires_at <= created_at + interval '14 days'",
            name="expires_ttl_bound",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    invited_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_role: Mapped[str] = mapped_column(Text, nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    redeemed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    redeemed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class QuotaEvent(Base):
    __tablename__ = "quota_events"
    __table_args__ = (
        CheckConstraint("char_length(repo_full_name) <= 201", name="repo_len"),
        CheckConstraint("event_type IN ('project_delete')", name="event_type_allowed"),
        Index("ix_quota_events_user_month", "user_id", "event_type", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    repo_full_name: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("project_id", "slug", name="uq_documents_project_slug"),
        UniqueConstraint("id", "project_id", name="uq_documents_id_project"),
        CheckConstraint(
            "slug ~ '^[a-z0-9][a-z0-9/_-]{0,199}$' AND slug NOT LIKE '%..%'",
            name="slug_safe",
        ),
        CheckConstraint("char_length(btrim(title)) BETWEEN 1 AND 255", name="title_len"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DocumentSection(Base):
    __tablename__ = "document_sections"
    __table_args__ = (
        ForeignKeyConstraint(
            ["document_id", "project_id"],
            ["documents.id", "documents.project_id"],
            ondelete="CASCADE",
            name="fk_doc_sections_doc_project",
        ),
        CheckConstraint("char_length(heading_path) BETWEEN 1 AND 512", name="heading_path_len"),
        CheckConstraint("position >= 0", name="position_non_negative"),
        CheckConstraint("char_length(content_markdown) <= 200000", name="content_len"),
        CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'", name="content_hash_hex"),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint("cardinality(code_identifiers) <= 500", name="identifiers_cap"),
        Index("ix_doc_sections_project_id", "project_id"),
        Index("ix_doc_sections_identifiers_gin", "code_identifiers", postgresql_using="gin"),
        Index(
            "ix_doc_sections_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    heading_path: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    code_identifiers: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )
    embedding: Mapped[list[float] | None] = mapped_column(Vector(768), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PrSyncJob(Base):
    __tablename__ = "pr_sync_jobs"
    __table_args__ = (
        UniqueConstraint("project_id", "merge_commit_sha", name="uq_pr_sync_project_sha"),
        CheckConstraint("pr_number > 0", name="pr_number_positive"),
        CheckConstraint("merge_commit_sha ~ '^[0-9a-f]{40,64}$'", name="sha_hex"),
        CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')", name="status_allowed"
        ),
        Index(
            "ix_pr_sync_jobs_queue",
            "status",
            "locked_until",
            "created_at",
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    merge_commit_sha: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'queued'"))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SectionRevision(Base):
    __tablename__ = "section_revisions"
    __table_args__ = (
        CheckConstraint("source IN ('ai', 'user')", name="source_allowed"),
        CheckConstraint(
            "status IN ('applied', 'pending_review', 'rejected')", name="status_allowed"
        ),
        CheckConstraint("base_content_hash ~ '^[0-9a-f]{64}$'", name="base_hash_hex"),
        CheckConstraint("char_length(proposed_markdown) <= 200000", name="proposed_len"),
        CheckConstraint(
            "(source = 'ai' AND edited_by_user_id IS NULL) "
            "OR (source = 'user' AND sync_job_id IS NULL AND status = 'applied')",
            name="source_actor_consistency",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("document_sections.id", ondelete="CASCADE"), nullable=False
    )
    sync_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pr_sync_jobs.id", ondelete="SET NULL"), nullable=True
    )
    edited_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    base_content_hash: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
