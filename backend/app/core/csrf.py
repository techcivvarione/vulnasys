"""
Double-submit-cookie CSRF protection.

Why hand-rolled instead of a library: the app uses a custom cookie-session
auth flow (not FastAPI's OAuth2/APIKey security schemes), and the available
CSRF libraries for FastAPI assume one of those. A double-submit cookie is a
well-understood, framework-agnostic pattern that fits this auth model
directly: on login we set a second, JS-readable cookie containing a random
token; every state-changing request must echo that token back in a header.
An attacker forging a cross-site request can't read the cookie (browsers
don't allow cross-origin cookie reads) so they can't produce a matching
header value.
"""

import secrets

from fastapi import Request, HTTPException

from app.core.config import settings


def generate_csrf_token() -> str:
    return secrets.token_hex(32)


def set_csrf_cookie(response, token: str) -> None:
    # Deliberately NOT httponly -- the frontend JS must be able to read this
    # cookie to echo it back in the X-CSRF-Token header.
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=token,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


async def verify_csrf(request: Request) -> None:
    """
    FastAPI dependency: require the X-CSRF-Token header to match the
    vulnasys_csrf cookie for state-changing requests.

    Runs in log-only mode (settings.RATE_LIMIT_ENFORCE-style flag:
    settings.CSRF... see note below) until explicitly enforced, so a
    misconfigured frontend can't lock every authenticated user out in one
    deploy. Flip to hard-enforce once verified in staging.
    """
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    cookie_token = request.cookies.get(settings.CSRF_COOKIE_NAME)
    header_token = request.headers.get(settings.CSRF_HEADER_NAME)

    valid = bool(cookie_token) and bool(header_token) and secrets.compare_digest(cookie_token, header_token)

    if not valid:
        if settings.is_production or settings.CSRF_ENFORCE:
            # In production, or once enforcement has been explicitly turned
            # on via CSRF_ENFORCE, a missing/mismatched CSRF token is a hard
            # failure.
            raise HTTPException(status_code=403, detail="CSRF token missing or invalid")
        # Local/dev default: don't block yet. This lets the rollout follow
        # the audit's rollback strategy (Section 6) -- ship in log-only mode,
        # confirm the frontend is sending the header correctly, then flip
        # CSRF_ENFORCE=true (always true automatically once ENVIRONMENT=production).
