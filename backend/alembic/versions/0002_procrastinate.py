"""Procrastinate 3.12.0 schema: job queue tables, functions and triggers for app.core.jobs.

A Procrastinate upgrade adds a new revision that runs the SQL files from the package's
`sql/migrations` folder between the old and the new version.
"""

from alembic import op
from procrastinate.schema import SchemaManager
from sqlalchemy.util import await_only

revision = "0002_procrastinate"
down_revision = "0001_kv"
branch_labels = None
depends_on = None


def _execute_script(sql: str) -> None:
    """Run a multi-statement script. asyncpg refuses several commands in one prepared statement."""
    connection = op.get_bind().connection.driver_connection
    if type(connection).__module__.startswith("asyncpg"):
        await_only(connection.execute(sql))
    else:
        op.execute(sql)


def upgrade() -> None:
    _execute_script(SchemaManager.get_schema())


def downgrade() -> None:
    op.execute(
        "DROP TABLE IF EXISTS procrastinate_periodic_defers, procrastinate_events, procrastinate_jobs, "
        "procrastinate_workers CASCADE"
    )
    op.execute(
        "DO $$ DECLARE f regprocedure; BEGIN "
        "FOR f IN SELECT oid::regprocedure FROM pg_proc WHERE proname LIKE 'procrastinate%' LOOP "
        "EXECUTE 'DROP FUNCTION ' || f || ' CASCADE'; END LOOP; END $$"
    )
    op.execute(
        "DROP TYPE IF EXISTS procrastinate_job_status, procrastinate_job_event_type, "
        "procrastinate_job_to_defer_v2, procrastinate_lock_mode CASCADE"
    )
