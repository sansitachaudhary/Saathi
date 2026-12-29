
from typing import Literal

from fastapi import (
    APIRouter,
    HTTPException,
    Depends,
    Request,
)

from pydantic import BaseModel

from app.config import settings

from app.services.mentor_demo import (
    list_demo_handoffs,
    get_demo_handoff,
    update_demo_handoff_status,
)


def require_demo_mode(request: Request):

    if not (
        settings.dry_run
        and settings.mentor_demo_mode
    ):
        raise HTTPException(
            status_code=404,
            detail="Not found",
        )

    if (
        request.client is None
        or request.client.host
        not in {"127.0.0.1", "::1"}
    ):
        raise HTTPException(
            status_code=403,
            detail="Local demo access only",
        )


router = APIRouter(
    prefix="/demo/mentor",
    tags=["Mentor Demo"],
    dependencies=[Depends(require_demo_mode)],
)


class StatusUpdate(BaseModel):

    status: Literal[
        "accepted",
        "declined",
        "done",
    ]


@router.get("/handoffs")
def list_handoffs():

    return {
        "demo": True,
        "handoffs": list_demo_handoffs(),
    }


@router.get("/handoffs/{handoff_id}")
def get_handoff(handoff_id: str):

    record = get_demo_handoff(handoff_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Handoff not found",
        )

    return record


@router.patch("/handoffs/{handoff_id}")
def update_handoff(
    handoff_id: str,
    payload: StatusUpdate,
):

    try:

        record = update_demo_handoff_status(
            handoff_id,
            payload.status,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Handoff not found",
        )

    return record
