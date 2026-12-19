"""Example of the API queuing a background job and reading its state. Delete it with `app/jobs/tasks.py:example`."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core import kv
from app.jobs import jobs, tasks

router = APIRouter(prefix="/example")


class ExampleRequest(BaseModel):
    name: str


@router.post("/jobs")
async def queue_example(body: ExampleRequest) -> dict[str, int | None]:
    return {"job_id": await jobs.defer(tasks.example, name=body.name)}


@router.get("/jobs/{job_id}")
async def example_status(job_id: int) -> dict[str, str | None]:
    status = await jobs.status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"status": status, "last_greeting": await kv.get("example:last")}
