# Importing the task modules here gives the API and the worker the same set of tasks.
from app.jobs import tasks  # noqa: F401
from app.jobs.app import jobs

__all__ = ["jobs"]
