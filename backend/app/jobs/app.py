"""The app's one `Jobs` object: the queue lives in the app's Postgres."""

from app.config import settings
from app.core.jobs import Jobs

# Every module that registers a task or a schedule on `jobs`.
TASK_MODULES = ("app.jobs.tasks",)

jobs = Jobs(settings.database_url, import_paths=TASK_MODULES)
