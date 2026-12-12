from alembic import context

# Import feature models to register their tables with the shared metadata.
from app.auth import models as auth_models  # noqa: F401
from app.bookings import models as booking_models  # noqa: F401
from app.events import models as event_models  # noqa: F401
from app.database import Base, database_url, get_engine


if context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
else:
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
