"""Mentor dashboard API. Callers send the access token from their Supabase login."""
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.config import settings
from app.services import mentor_assignments as assignments
from app.services.mentor_requests import is_enabled, notify_founder


@dataclass(frozen=True)
class Mentor:
    user_id: UUID
    name: str


async def fetch_user_id(token: str) -> UUID:
    """Ask Supabase who this token belongs to."""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
                headers={"apikey": settings.supabase_anon_key, "Authorization": f"Bearer {token}"},
            )
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail="Login service unavailable") from e
    if r.status_code in (401, 403):
        raise HTTPException(status_code=401, detail="Please log in again")
    if r.status_code != 200:
        raise HTTPException(status_code=503, detail="Login service unavailable")
    return UUID(r.json()["id"])


async def require_mentor(authorization: str = Header(default="")) -> Mentor:
    if not is_enabled():
        raise HTTPException(status_code=404, detail="Not found")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Please log in")
    user_id = await fetch_user_id(token)
    name = await run_in_threadpool(assignments.get_mentor_name, user_id)
    if name is None:
        raise HTTPException(status_code=403, detail="Not an approved mentor")
    return Mentor(user_id, name)


router = APIRouter(prefix="/api/mentor", tags=["Mentor"])


class StatusUpdate(BaseModel):
    status: Literal["accepted", "declined", "done"]


@router.get("/handoffs")
def list_handoffs(mentor: Mentor = Depends(require_mentor)):
    assignments.assign_waiting()
    return {"mentor": mentor.name, "handoffs": assignments.list_handoffs(mentor.user_id)}


@router.get("/handoffs/{handoff_id}")
def get_handoff(handoff_id: UUID, mentor: Mentor = Depends(require_mentor)):
    record = assignments.get_handoff(handoff_id, mentor.user_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Handoff not found")
    return record


@router.patch("/handoffs/{handoff_id}")
async def update_handoff(handoff_id: UUID, body: StatusUpdate, mentor: Mentor = Depends(require_mentor)):
    updated = await run_in_threadpool(
        assignments.update_status, handoff_id, mentor.user_id, body.status)
    if updated is None:
        if await run_in_threadpool(assignments.get_handoff, handoff_id, mentor.user_id):
            raise HTTPException(status_code=409, detail="Invalid status transition.")
        raise HTTPException(status_code=404, detail="Handoff not found")
    record, phone = updated
    await notify_founder(phone, body.status)
    return record
