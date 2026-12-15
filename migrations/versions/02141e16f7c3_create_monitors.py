from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision = "02141e16f7c3"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.create_table(
        "monitors",

        sa.Column(
            "id",
            sa.Integer(),
            sa.Identity(always=False),
            nullable=False,
        ),

        sa.Column(
            "name",
            sa.String(length=100),
            nullable=False,
        ),

        sa.Column(
            "url",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "interval_seconds",
            sa.Integer(),
            server_default=sa.text("60"),
            nullable=False,
        ),

        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),

        sa.CheckConstraint(
            "char_length(name) >= 1",
            name="ck_monitors_name_min_length",
        ),

        sa.CheckConstraint(
            "interval_seconds >= 10 AND interval_seconds <= 3600",
            name="ck_monitors_interval_seconds_range",
        ),

        sa.PrimaryKeyConstraint(
            "id",
            name="pk_monitors",
        ),
    )


def downgrade() -> None:

    op.drop_table("monitors")