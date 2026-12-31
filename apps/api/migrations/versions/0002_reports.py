"""Działki użytkownika, raporty, kolejka zadań i Row Level Security"""

from alembic import op

revision: str = "0002"
down_revision: str = "0001"
branch_labels: None = None
depends_on: None = None

TABLES = """
CREATE TABLE app.parcels (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL,
    parcel_id text NOT NULL,
    snapshot jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (user_id, parcel_id),
    UNIQUE (id, user_id)
);

CREATE TABLE app.reports (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL,
    parcel_ref uuid NOT NULL,
    version integer NOT NULL,
    status text NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'done', 'failed')),
    planned_house text,
    result jsonb NOT NULL DEFAULT '{}',
    error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    FOREIGN KEY (parcel_ref, user_id) REFERENCES app.parcels (id, user_id) ON DELETE CASCADE,
    UNIQUE (parcel_ref, version),
    UNIQUE (id, user_id)
);
CREATE INDEX reports_user ON app.reports (user_id);
-- Podwójne kliknięcie nie może uruchomić dwóch analiz tej samej działki.
CREATE UNIQUE INDEX reports_one_active ON app.reports (parcel_ref)
    WHERE status IN ('queued', 'running');

CREATE TABLE app.report_steps (
    report_id uuid NOT NULL,
    user_id uuid NOT NULL,
    name text NOT NULL,
    position integer NOT NULL,
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'done', 'unavailable')),
    PRIMARY KEY (report_id, name),
    FOREIGN KEY (report_id, user_id) REFERENCES app.reports (id, user_id) ON DELETE CASCADE
);

CREATE TABLE app.jobs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    report_id uuid NOT NULL UNIQUE,
    user_id uuid NOT NULL,
    attempts integer NOT NULL DEFAULT 0,
    run_at timestamptz NOT NULL DEFAULT now(),
    lock_token uuid,
    locked_until timestamptz,
    FOREIGN KEY (report_id, user_id) REFERENCES app.reports (id, user_id) ON DELETE CASCADE
);
CREATE INDEX jobs_run_at ON app.jobs (run_at);

-- Bez klucza obcego: usunięcie raportu nie może zwracać limitu.
CREATE TABLE app.report_usage (
    report_id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX report_usage_user ON app.report_usage (user_id, created_at);
"""

GRANTS = {
    "parcels": "SELECT, INSERT, UPDATE, DELETE",
    "reports": "SELECT, INSERT, UPDATE, DELETE",
    "report_steps": "SELECT, INSERT, UPDATE",
    "jobs": "SELECT, INSERT",
    "report_usage": "SELECT, INSERT",
}


def upgrade() -> None:
    # Osobny schemat, bo „public” jest w Supabase wystawiony przez REST.
    op.execute("CREATE SCHEMA app")
    # Rola jest wspólna dla całego serwera, więc może już istnieć.
    op.execute(
        "DO $$ BEGIN CREATE ROLE geoai_app NOLOGIN; "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$"
    )
    op.execute("GRANT geoai_app TO CURRENT_USER")
    op.execute("GRANT USAGE ON SCHEMA app TO geoai_app")
    op.execute(TABLES)
    for table, privileges in GRANTS.items():
        op.execute(f"GRANT {privileges} ON app.{table} TO geoai_app")
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        # Brak ustawionego użytkownika daje NULL, czyli żadnych wierszy.
        op.execute(
            f"CREATE POLICY own_rows ON app.{table} TO geoai_app "
            "USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)"
        )


def downgrade() -> None:
    op.execute("DROP SCHEMA app CASCADE")
