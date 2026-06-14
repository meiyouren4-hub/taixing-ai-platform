"""
Canonical Data Schema Migration.

Entities: Character, Faction, Event, Location, Timeline, Lore
All entities have: UUID PK, created_at, updated_at, source_chapter_start,
                   source_chapter_end, aliases

Revision ID: 001_canonical_schema
Revises: None
Create Date: 2026-06-14
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001_canonical_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- Character ---
    op.create_table(
        "canonical_characters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(200), nullable=False, index=True),
        sa.Column("aliases", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("description", sa.Text, nullable=True, server_default=""),
        sa.Column("faction", sa.String(100), nullable=True, server_default=""),
        sa.Column("power_level", sa.Integer, nullable=True, server_default="50"),
        sa.Column("morale", sa.Integer, nullable=True, server_default="50"),
        sa.Column("status", sa.String(50), nullable=True, server_default="idle"),
        sa.Column("importance", sa.String(20), nullable=True, server_default="normal"),
        sa.Column("embedding", postgresql.ARRAY(sa.Float), nullable=True),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_characters_name", "canonical_characters", ["name"], unique=True)

    # --- Faction ---
    op.create_table(
        "canonical_factions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(200), nullable=False, index=True),
        sa.Column("aliases", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("description", sa.Text, nullable=True, server_default=""),
        sa.Column("leader", sa.String(100), nullable=True, server_default=""),
        sa.Column("faction_type", sa.String(50), nullable=True, server_default=""),
        sa.Column("embedding", postgresql.ARRAY(sa.Float), nullable=True),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_factions_name", "canonical_factions", ["name"], unique=True)

    # --- Event ---
    op.create_table(
        "canonical_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False, index=True),
        sa.Column("aliases", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("description", sa.Text, nullable=True, server_default=""),
        sa.Column("participants", postgresql.JSONB, nullable=True, server_default="[]"),
        sa.Column("embedding", postgresql.ARRAY(sa.Float), nullable=True),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_events_name", "canonical_events", ["name"])

    # --- Location (NEW) ---
    op.create_table(
        "canonical_locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(200), nullable=False, index=True),
        sa.Column("aliases", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("description", sa.Text, nullable=True, server_default=""),
        sa.Column("location_type", sa.String(50), nullable=True, server_default=""),
        sa.Column("parent_location", sa.String(100), nullable=True, server_default=""),
        sa.Column("embedding", postgresql.ARRAY(sa.Float), nullable=True),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_locations_name", "canonical_locations", ["name"], unique=True)

    # --- Timeline (NEW) ---
    op.create_table(
        "canonical_timelines",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False, index=True),
        sa.Column("aliases", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("description", sa.Text, nullable=True, server_default=""),
        sa.Column("tick_number", sa.Integer, nullable=True, server_default="0"),
        sa.Column("event_references", postgresql.JSONB, nullable=True, server_default="[]"),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )

    # --- Lore (NEW) ---
    op.create_table(
        "canonical_lore",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False, index=True),
        sa.Column("aliases", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("content", sa.Text, nullable=True, server_default=""),
        sa.Column("category", sa.String(50), nullable=True, server_default="general"),
        sa.Column("tags", postgresql.JSONB, nullable=True, server_default="[]"),
        sa.Column("embedding", postgresql.ARRAY(sa.Float), nullable=True),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_lore_name", "canonical_lore", ["name"], unique=True)

    # --- Canonical Relations Table ---
    op.create_table(
        "canonical_relations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("source_entity_type", sa.String(50), nullable=False),
        sa.Column("source_entity_name", sa.String(200), nullable=False, index=True),
        sa.Column("target_entity_type", sa.String(50), nullable=False),
        sa.Column("target_entity_name", sa.String(200), nullable=False, index=True),
        sa.Column("relationship_type", sa.String(50), nullable=False, index=True),
        sa.Column("strength", sa.String(20), nullable=True, server_default="medium"),
        sa.Column("context", sa.Text, nullable=True, server_default=""),
        sa.Column("source_chapter_start", sa.String(20), nullable=True, server_default=""),
        sa.Column("source_chapter_end", sa.String(20), nullable=True, server_default=""),
        sa.Column("extra", postgresql.JSONB, nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_canonical_relations_type", "canonical_relations", ["relationship_type"])


def downgrade() -> None:
    op.drop_table("canonical_relations")
    op.drop_table("canonical_lore")
    op.drop_table("canonical_timelines")
    op.drop_table("canonical_locations")
    op.drop_table("canonical_events")
    op.drop_table("canonical_factions")
    op.drop_table("canonical_characters")
