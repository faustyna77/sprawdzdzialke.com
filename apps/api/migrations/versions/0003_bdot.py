"""Obiekty BDOT10k i stan „brak pokrycia” w krokach raportu"""

from alembic import op

revision: str = "0003"
down_revision: str = "0002"
branch_labels: None = None
depends_on: None = None

STATUSES = "ALTER TABLE app.report_steps ADD CONSTRAINT report_steps_status_check CHECK (status IN "


def upgrade() -> None:
    # Dane publiczne, wspólne dla wszystkich. Czyta je tylko worker.
    op.execute("""
        CREATE TABLE app.bdot_counties (
            county text PRIMARY KEY,
            data_date date NOT NULL,
            imported_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE app.bdot_features (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            county text NOT NULL REFERENCES app.bdot_counties ON DELETE CASCADE,
            kind text NOT NULL CHECK (kind IN ('road', 'water', 'power', 'pipe')),
            label text NOT NULL,
            geom geometry(LineString, 2180) NOT NULL
        )
    """)
    op.execute("CREATE INDEX bdot_features_geom ON app.bdot_features USING gist (geom)")
    op.execute("CREATE INDEX bdot_features_county ON app.bdot_features (county)")
    for table in ("bdot_counties", "bdot_features"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE app.report_steps DROP CONSTRAINT report_steps_status_check")
    op.execute(STATUSES + "('pending', 'running', 'done', 'no_coverage', 'unavailable'))")


def downgrade() -> None:
    op.execute("DROP TABLE app.bdot_features, app.bdot_counties")
    op.execute("UPDATE app.report_steps SET status = 'done' WHERE status = 'no_coverage'")
    op.execute("ALTER TABLE app.report_steps DROP CONSTRAINT report_steps_status_check")
    op.execute(STATUSES + "('pending', 'running', 'done', 'unavailable'))")
