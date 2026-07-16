"""
Minimal structured-enough logging setup (audit Section 2.5 / 17.2: the
backend previously had no logging configuration at all, meaning
`logging.warning(...)` calls -- including the one-time bootstrap admin
password notice -- would silently go nowhere unless something else in the
process happened to configure the root logger first).

Deliberately simple for Phase 1: plain text to stdout, level from settings.
JSON structured logging / log aggregation shipping is a Phase 2+ concern
once there's an actual log pipeline (ELK, CloudWatch, etc.) to send to.
"""

import logging

from app.core.config import settings


def configure_logging() -> None:
    level = logging.DEBUG if settings.DEBUG else logging.INFO
    # force=True: uvicorn configures the root logger (via its own
    # dictConfig) before importing the app module, which makes a plain
    # basicConfig() call here a silent no-op -- basicConfig only acts if
    # the root logger has no handlers yet. force=True replaces whatever
    # uvicorn set up so our format/handler actually takes effect, without
    # this the bootstrap admin's one-time password would never be visible
    # anywhere.
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
    # Keep SQLAlchemy's own engine logging quiet unless DEBUG is on --
    # otherwise every query gets echoed, which is noisy and can leak query
    # parameter values (including password hashes) into logs.
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.DEBUG else logging.WARNING
    )
