"""Switch for winding the service down. Off unless SITE_CLOSING is set.

Blocks new accounts and mailing-list sign-ups only. Existing users keep signing
in, so they can still export or delete their data before the site closes.
"""

import os

from fastapi import HTTPException

SITE_CLOSING = os.getenv("SITE_CLOSING", "").strip().lower() in {"1", "true", "yes", "on"}


def require_signups_open() -> None:
    if SITE_CLOSING:
        raise HTTPException(
            status_code=403,
            detail="DongAnh Capital closes on 31 May 2027 and is no longer accepting new sign-ups.",
        )
