from alembic import context

from geoai.db import get_engine

if context.is_offline_mode():
    raise RuntimeError("Migracje wymagają połączenia z bazą")

with get_engine().connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
