"""Timeline AND Activity tabs share this one audit_log-derived feed --
see app/api/schemas/assets/timeline.py for why the spec's two separate
tabs weren't implemented as two duplicate endpoints."""
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.auth.deps import get_current_user

from app.api.schemas.assets.timeline import AssetTimelineEventOut
from app.services.assets import timeline_service as svc

router = APIRouter(tags=["asset-timeline"])


def _get_events(asset_id, response, limit, offset, user, db):
    events, actors, total = svc.list_timeline(db, asset_id, user, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)

    out = []
    for e in events:
        item = AssetTimelineEventOut.model_validate(e)
        item.actor_username = actors.get(e.actor_user_id)
        out.append(item)
    return out


@router.get("/assets/{asset_id}/timeline", response_model=list[AssetTimelineEventOut])
def get_timeline(
    asset_id: int,
    response: Response,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_events(asset_id, response, limit, offset, user, db)


@router.get("/assets/{asset_id}/activity", response_model=list[AssetTimelineEventOut])
def get_activity(
    asset_id: int,
    response: Response,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Same feed as /timeline -- kept as a distinct path since the module
    spec lists "Timeline" and "Activity" as separate workspace tabs, even
    though they render identical data by design (see module docstring)."""
    return _get_events(asset_id, response, limit, offset, user, db)
