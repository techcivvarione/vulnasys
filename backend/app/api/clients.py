"""
Module 2 -- Clients (PRD Section 3, Module 2).

Scope, grounded in the PRD text and the user's explicit goals for this
module (Client List, Client Details, Contacts, Client Notes, Client
Status, Industry, Tags, Search, Filters, Pagination, Soft Delete, Restore,
Audit Logs, Activity Timeline, Dashboard statistics, Role-based
permissions):

  - Contracts/MSAs, Compliance Requirements, Portal Access, and the
    Client Onboarding Wizard are all described in the PRD's Client Profile
    spec but were not requested in this module's goals -- not built here,
    to avoid inventing functionality beyond what was asked for.
  - RBAC follows the PRD's Module 2 permissions exactly: "Admin, Team
    Lead, Project Manager (full); Pentester/Reviewer (read-only)". The
    closest real role to Pentester/Reviewer in this codebase is Analyst
    (see app/db/bootstrap.py's 4 real roles). The PRD further says
    Pentester/Reviewer access should be "scoped to assigned clients", but
    no client-level assignment mechanism exists anywhere in this codebase
    (the only real assignment table, AssetUser, operates at the Asset
    level and Assets aren't linked to Clients). Building a new assignment
    mechanism is out of scope for this module, so Analyst gets read-only
    access to ALL clients rather than a fabricated subset -- documented
    here as a known gap, the same way earlier gaps in this codebase have
    been handled.
  - "Every Client can own multiple Projects": Project has no client_id FK
    (it only has a free-text client_name column) and adding one would
    modify the Projects module, which this task explicitly excludes. The
    read-only GET /clients/{id}/projects endpoint below instead queries
    the existing Project table by matching Project.client_name to this
    client's name -- zero changes to app/api/projects.py or the Project
    model. Engagements are explicitly not built in this module; a future
    Engagement table would add a plain client_id FK to clients.id exactly
    like ClientContact/ClientNote/ClientTag do below, so nothing here
    blocks that.
  - Activity Timeline reuses the existing audit_log table/record_audit_event
    helper (added in Phase 1) rather than a new table -- every mutation in
    this file is logged with resource_type="client" and resource_id set to
    the *parent* client's id (even for a contact/note/tag change), so a
    single query against audit_log produces the full per-client timeline.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.client import Client, ALLOWED_CLIENT_STATUSES
from app.models.client_contact import ClientContact, ALLOWED_CONTACT_ROLE_TYPES
from app.models.client_note import ClientNote
from app.models.client_tag import ClientTag
from app.models.user import User
from app.models.project import Project
from app.models.audit_log import AuditLog

from app.api.schemas.client import (
    ClientCreate,
    ClientUpdate,
    ClientOut,
    ClientContactCreate,
    ClientContactUpdate,
    ClientContactOut,
    ClientNoteCreate,
    ClientNoteUpdate,
    ClientNoteOut,
    ClientTagCreate,
    ClientTagOut,
    ClientActivityOut,
    ClientProjectOut,
    ClientStatsOut,
)

from app.auth.deps import get_current_user
from app.deps.auth import require_role
from app.core.audit import record_audit_event
from app.core.csrf import verify_csrf

from datetime import datetime, timedelta

router = APIRouter(prefix="/clients", tags=["clients"])

FULL_ACCESS_ROLES = ("Admin", "Team Lead", "Project Manager")


# ============================================================================
# Helpers
# ============================================================================

def _get_client_or_404(db: Session, client_id: int, include_deleted: bool = True) -> Client:
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client or (not include_deleted and client.deleted_at is not None):
        raise HTTPException(status_code=404, detail="Client not found")
    return client


def _serialize_clients(db: Session, clients: list) -> list:
    """Batch-hydrate tags/contact counts/note counts/owner usernames for a
    page of clients -- avoids an N+1 lookup per row (same convention
    established in app/api/dashboard.py's QA pass)."""
    if not clients:
        return []

    client_ids = [c.id for c in clients]

    tags_by_client: dict = {cid: [] for cid in client_ids}
    for row in db.query(ClientTag.client_id, ClientTag.tag).filter(ClientTag.client_id.in_(client_ids)).all():
        tags_by_client[row[0]].append(row[1])

    contact_counts = dict(
        db.query(ClientContact.client_id, func.count(ClientContact.id))
        .filter(ClientContact.client_id.in_(client_ids))
        .group_by(ClientContact.client_id)
        .all()
    )
    note_counts = dict(
        db.query(ClientNote.client_id, func.count(ClientNote.id))
        .filter(ClientNote.client_id.in_(client_ids))
        .group_by(ClientNote.client_id)
        .all()
    )

    owner_ids = {c.account_owner_id for c in clients if c.account_owner_id}
    owners_by_id = (
        {u.id: u.username for u in db.query(User).filter(User.id.in_(owner_ids)).all()}
        if owner_ids
        else {}
    )

    results = []
    for c in clients:
        out = ClientOut.model_validate(c)
        out.tags = sorted(tags_by_client.get(c.id, []))
        out.contact_count = contact_counts.get(c.id, 0)
        out.note_count = note_counts.get(c.id, 0)
        out.account_owner_username = owners_by_id.get(c.account_owner_id)
        results.append(out)
    return results


def _validate_status(status: str) -> None:
    if status not in ALLOWED_CLIENT_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Allowed: {', '.join(sorted(ALLOWED_CLIENT_STATUSES))}",
        )


def _validate_role_type(role_type: str) -> None:
    if role_type not in ALLOWED_CONTACT_ROLE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid role_type. Allowed: {', '.join(sorted(ALLOWED_CONTACT_ROLE_TYPES))}",
        )


def _validate_account_owner(db: Session, account_owner_id: int | None) -> None:
    if account_owner_id is None:
        return
    if not db.query(User).filter(User.id == account_owner_id).first():
        raise HTTPException(status_code=400, detail="account_owner_id does not reference an existing user")


# ============================================================================
# CREATE
# ============================================================================
@router.post("/", response_model=ClientOut)
def create_client(
    payload: ClientCreate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    status = payload.status or "Active"
    _validate_status(status)
    _validate_account_owner(db, payload.account_owner_id)

    client = Client(
        name=payload.name,
        industry=payload.industry,
        status=status,
        account_owner_id=payload.account_owner_id,
        created_by=user.id,
    )
    db.add(client)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="A client with this name already exists")
    db.refresh(client)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.create",
        resource_type="client",
        resource_id=client.id,
        metadata={"name": client.name},
    )

    return _serialize_clients(db, [client])[0]


# ============================================================================
# LIST (search, filter, sort, pagination)
# ============================================================================
@router.get("/", response_model=list[ClientOut])
def list_clients(
    response: Response,
    search: str | None = Query(None, description="Matches client name or industry"),
    status: str | None = Query(None),
    industry: str | None = Query(None),
    account_owner_id: int | None = Query(None),
    include_deleted: bool = Query(False),
    sort_by: str = Query("name", pattern="^(name|status|industry|created_at|updated_at)$"),
    sort_dir: str = Query("asc", pattern="^(asc|desc)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Client)

    if not include_deleted:
        query = query.filter(Client.deleted_at.is_(None))
    if status:
        _validate_status(status)
        query = query.filter(Client.status == status)
    if industry:
        query = query.filter(Client.industry == industry)
    if account_owner_id:
        query = query.filter(Client.account_owner_id == account_owner_id)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Client.name.ilike(like), Client.industry.ilike(like)))

    total = query.count()
    response.headers["X-Total-Count"] = str(total)

    sort_col = getattr(Client, sort_by)
    sort_col = sort_col.desc() if sort_dir == "desc" else sort_col.asc()

    clients = query.order_by(sort_col).offset(offset).limit(limit).all()
    return _serialize_clients(db, clients)


# ============================================================================
# DASHBOARD STATISTICS (must be declared before /{client_id})
# ============================================================================
@router.get("/stats", response_model=ClientStatsOut)
def client_stats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    active_query = db.query(Client).filter(Client.deleted_at.is_(None))

    total_clients = active_query.count()

    by_status = {s: 0 for s in sorted(ALLOWED_CLIENT_STATUSES)}
    for s, count in (
        active_query.with_entities(Client.status, func.count(Client.id)).group_by(Client.status).all()
    ):
        by_status[s] = count

    industry_rows = (
        active_query.filter(Client.industry.isnot(None))
        .with_entities(Client.industry, func.count(Client.id))
        .group_by(Client.industry)
        .order_by(func.count(Client.id).desc())
        .limit(10)
        .all()
    )
    by_industry = [{"industry": i, "count": c} for i, c in industry_rows]

    since = datetime.utcnow() - timedelta(days=30)
    added_last_30_days = active_query.filter(Client.created_at >= since).count()

    return ClientStatsOut(
        total_clients=total_clients,
        by_status=by_status,
        by_industry=by_industry,
        added_last_30_days=added_last_30_days,
    )


# ============================================================================
# DETAIL
# ============================================================================
@router.get("/{client_id}", response_model=ClientOut)
def get_client(
    client_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client = _get_client_or_404(db, client_id, include_deleted=True)
    return _serialize_clients(db, [client])[0]


# ============================================================================
# UPDATE
# ============================================================================
@router.patch("/{client_id}", response_model=ClientOut)
def update_client(
    client_id: int,
    payload: ClientUpdate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    client = _get_client_or_404(db, client_id, include_deleted=True)

    changes = {}
    if payload.name is not None:
        changes["name"] = payload.name
        client.name = payload.name
    if payload.industry is not None:
        changes["industry"] = payload.industry
        client.industry = payload.industry
    if payload.status is not None:
        _validate_status(payload.status)
        changes["status"] = payload.status
        client.status = payload.status
    if payload.account_owner_id is not None:
        _validate_account_owner(db, payload.account_owner_id)
        changes["account_owner_id"] = payload.account_owner_id
        client.account_owner_id = payload.account_owner_id

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="A client with this name already exists")
    db.refresh(client)

    if changes:
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="client.update",
            resource_type="client",
            resource_id=client.id,
            metadata=changes,
        )

    return _serialize_clients(db, [client])[0]


# ============================================================================
# ARCHIVE (soft delete) / RESTORE
# ============================================================================
@router.post("/{client_id}/archive", response_model=ClientOut)
def archive_client(
    client_id: int,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    client = _get_client_or_404(db, client_id, include_deleted=True)
    if client.deleted_at is not None:
        raise HTTPException(status_code=400, detail="Client is already archived")

    client.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(client)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.archive",
        resource_type="client",
        resource_id=client.id,
    )

    return _serialize_clients(db, [client])[0]


@router.post("/{client_id}/restore", response_model=ClientOut)
def restore_client(
    client_id: int,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    client = _get_client_or_404(db, client_id, include_deleted=True)
    if client.deleted_at is None:
        raise HTTPException(status_code=400, detail="Client is not archived")

    client.deleted_at = None
    db.commit()
    db.refresh(client)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.restore",
        resource_type="client",
        resource_id=client.id,
    )

    return _serialize_clients(db, [client])[0]


# ============================================================================
# CONTACTS
# ============================================================================
@router.get("/{client_id}/contacts", response_model=list[ClientContactOut])
def list_contacts(
    client_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    return (
        db.query(ClientContact)
        .filter(ClientContact.client_id == client_id)
        .order_by(ClientContact.created_at.desc())
        .all()
    )


@router.post("/{client_id}/contacts", response_model=ClientContactOut)
def create_contact(
    client_id: int,
    payload: ClientContactCreate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    if payload.role_type:
        _validate_role_type(payload.role_type)

    contact = ClientContact(
        client_id=client_id,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        role_type=payload.role_type,
        created_by=user.id,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.contact.create",
        resource_type="client",
        resource_id=client_id,
        metadata={"contact_id": contact.id, "name": contact.name},
    )

    return contact


@router.patch("/{client_id}/contacts/{contact_id}", response_model=ClientContactOut)
def update_contact(
    client_id: int,
    contact_id: int,
    payload: ClientContactUpdate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    contact = (
        db.query(ClientContact)
        .filter(ClientContact.id == contact_id, ClientContact.client_id == client_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    changes = {}
    if payload.name is not None:
        changes["name"] = payload.name
        contact.name = payload.name
    if payload.email is not None:
        changes["email"] = payload.email
        contact.email = payload.email
    if payload.phone is not None:
        changes["phone"] = payload.phone
        contact.phone = payload.phone
    if payload.role_type is not None:
        _validate_role_type(payload.role_type)
        changes["role_type"] = payload.role_type
        contact.role_type = payload.role_type

    db.commit()
    db.refresh(contact)

    if changes:
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="client.contact.update",
            resource_type="client",
            resource_id=client_id,
            metadata={"contact_id": contact.id, **changes},
        )

    return contact


@router.delete("/{client_id}/contacts/{contact_id}", status_code=204)
def delete_contact(
    client_id: int,
    contact_id: int,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    contact = (
        db.query(ClientContact)
        .filter(ClientContact.id == contact_id, ClientContact.client_id == client_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    db.delete(contact)
    db.commit()

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.contact.delete",
        resource_type="client",
        resource_id=client_id,
        metadata={"contact_id": contact_id},
    )
    return None


# ============================================================================
# NOTES
# ============================================================================
@router.get("/{client_id}/notes", response_model=list[ClientNoteOut])
def list_notes(
    client_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    notes = (
        db.query(ClientNote)
        .filter(ClientNote.client_id == client_id)
        .order_by(ClientNote.created_at.desc())
        .all()
    )
    author_ids = {n.created_by for n in notes}
    authors = (
        {u.id: u.username for u in db.query(User).filter(User.id.in_(author_ids)).all()}
        if author_ids
        else {}
    )
    out = []
    for n in notes:
        item = ClientNoteOut.model_validate(n)
        item.created_by_username = authors.get(n.created_by)
        out.append(item)
    return out


@router.post("/{client_id}/notes", response_model=ClientNoteOut)
def create_note(
    client_id: int,
    payload: ClientNoteCreate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)

    note = ClientNote(client_id=client_id, body=payload.body, created_by=user.id)
    db.add(note)
    db.commit()
    db.refresh(note)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.note.create",
        resource_type="client",
        resource_id=client_id,
        metadata={"note_id": note.id},
    )

    out = ClientNoteOut.model_validate(note)
    out.created_by_username = user.username
    return out


@router.patch("/{client_id}/notes/{note_id}", response_model=ClientNoteOut)
def update_note(
    client_id: int,
    note_id: int,
    payload: ClientNoteUpdate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    note = db.query(ClientNote).filter(ClientNote.id == note_id, ClientNote.client_id == client_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    note.body = payload.body
    db.commit()
    db.refresh(note)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.note.update",
        resource_type="client",
        resource_id=client_id,
        metadata={"note_id": note.id},
    )

    out = ClientNoteOut.model_validate(note)
    author = db.query(User).filter(User.id == note.created_by).first()
    out.created_by_username = author.username if author else None
    return out


@router.delete("/{client_id}/notes/{note_id}", status_code=204)
def delete_note(
    client_id: int,
    note_id: int,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    note = db.query(ClientNote).filter(ClientNote.id == note_id, ClientNote.client_id == client_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    db.delete(note)
    db.commit()

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.note.delete",
        resource_type="client",
        resource_id=client_id,
        metadata={"note_id": note_id},
    )
    return None


# ============================================================================
# TAGS
# ============================================================================
@router.get("/{client_id}/tags", response_model=list[ClientTagOut])
def list_tags(
    client_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    return (
        db.query(ClientTag)
        .filter(ClientTag.client_id == client_id)
        .order_by(ClientTag.tag.asc())
        .all()
    )


@router.post("/{client_id}/tags", response_model=ClientTagOut)
def add_tag(
    client_id: int,
    payload: ClientTagCreate,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)

    existing = (
        db.query(ClientTag)
        .filter(ClientTag.client_id == client_id, ClientTag.tag == payload.tag)
        .first()
    )
    if existing:
        return existing

    tag = ClientTag(client_id=client_id, tag=payload.tag, created_by=user.id)
    db.add(tag)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(ClientTag)
            .filter(ClientTag.client_id == client_id, ClientTag.tag == payload.tag)
            .first()
        )
        if existing:
            return existing
        raise HTTPException(status_code=400, detail="Could not add tag")
    db.refresh(tag)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.tag.add",
        resource_type="client",
        resource_id=client_id,
        metadata={"tag": tag.tag},
    )

    return tag


@router.delete("/{client_id}/tags/{tag_id}", status_code=204)
def remove_tag(
    client_id: int,
    tag_id: int,
    user: User = Depends(require_role(*FULL_ACCESS_ROLES)),
    db: Session = Depends(get_db),
    _csrf=Depends(verify_csrf),
):
    _get_client_or_404(db, client_id, include_deleted=True)
    tag = db.query(ClientTag).filter(ClientTag.id == tag_id, ClientTag.client_id == client_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    tag_value = tag.tag
    db.delete(tag)
    db.commit()

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="client.tag.remove",
        resource_type="client",
        resource_id=client_id,
        metadata={"tag": tag_value},
    )
    return None


# ============================================================================
# ACTIVITY TIMELINE (derived from audit_log -- no new table)
# ============================================================================
@router.get("/{client_id}/activity", response_model=list[ClientActivityOut])
def client_activity(
    client_id: int,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    response: Response = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_client_or_404(db, client_id, include_deleted=True)

    query = (
        db.query(AuditLog)
        .filter(AuditLog.resource_type == "client", AuditLog.resource_id == client_id)
    )
    total = query.count()
    if response is not None:
        response.headers["X-Total-Count"] = str(total)

    events = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()

    actor_ids = {e.actor_user_id for e in events if e.actor_user_id}
    actors = (
        {u.id: u.username for u in db.query(User).filter(User.id.in_(actor_ids)).all()}
        if actor_ids
        else {}
    )

    out = []
    for e in events:
        item = ClientActivityOut.model_validate(e)
        item.actor_username = actors.get(e.actor_user_id)
        out.append(item)
    return out


# ============================================================================
# LINKED PROJECTS (read-only, matched by client_name -- Projects module
# untouched; see module docstring above)
# ============================================================================
@router.get("/{client_id}/projects", response_model=list[ClientProjectOut])
def client_projects(
    client_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    client = _get_client_or_404(db, client_id, include_deleted=True)

    projects = (
        db.query(Project)
        .filter(Project.client_name == client.name)
        .order_by(Project.created_at.desc())
        .all()
    )

    return [
        ClientProjectOut(
            id=p.id,
            name=p.name,
            status=p.status,
            environment=p.environment,
            start_date=p.start_date.isoformat() if p.start_date else None,
            end_date=p.end_date.isoformat() if p.end_date else None,
        )
        for p in projects
    ]
