"""Client object for the Social Infrastructure Scorecard API."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from socialinfrascorepy._utils import SIScorecardError

# The public scorecard project. The key is the public publishable key the
# website ships in its web bundle; row-level security guards the data.
DEFAULT_SUPABASE_URL = "https://annuvayiqynyksnzkpoy.supabase.co"
DEFAULT_ANON_KEY = "sb_publishable_SS0DtvFh990Zcj-6q7t4nw_VRdCF_Vb"


@dataclass(frozen=True)
class SIClient:
    """Lightweight, immutable configuration object used by every API call.

    Attributes
    ----------
    supabase_url : str
        Supabase project URL (e.g. ``https://project.supabase.co``).
    anon_key : str
        Supabase anon / publishable API key.
    access_token : str or None
        Authenticated access token (populated after sign-in).
    refresh_token : str or None
        Refresh token (populated after sign-in).
    """

    supabase_url: str
    anon_key: str
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None


def client(
    supabase_url: Optional[str] = None,
    anon_key: Optional[str] = None,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
) -> SIClient:
    """Create a socialinfrascorepy API client.

    No setup is needed: with no arguments the client points at the public
    scorecard project. The arguments and the environment variables only
    override that default.

    Parameters
    ----------
    supabase_url : str, optional
        Supabase project URL. Precedence: this argument, then the
        ``SUPABASE_URL`` environment variable, then the public scorecard
        project.
    anon_key : str, optional
        Supabase publishable API key. Precedence: this argument, then the
        ``SUPABASE_ANON_KEY`` environment variable, then the public
        publishable key.
    access_token : str, optional
        Authenticated access token.
    refresh_token : str, optional
        Refresh token.

    Returns
    -------
    SIClient
        A client object passed to all other package functions.

    Raises
    ------
    SIScorecardError
        If a value is given but is an empty string.

    Examples
    --------
    >>> import socialinfrascorepy as si
    >>> cli = si.client()
    """
    if supabase_url is None:
        supabase_url = os.environ.get("SUPABASE_URL") or DEFAULT_SUPABASE_URL
    if anon_key is None:
        anon_key = os.environ.get("SUPABASE_ANON_KEY") or DEFAULT_ANON_KEY

    if not isinstance(supabase_url, str) or not supabase_url.strip():
        raise SIScorecardError("`supabase_url` must be a non-empty string.")
    if not isinstance(anon_key, str) or not anon_key.strip():
        raise SIScorecardError("`anon_key` must be a non-empty string.")

    return SIClient(
        supabase_url=supabase_url.strip().rstrip("/"),
        anon_key=anon_key.strip(),
        access_token=str(access_token) if access_token is not None else None,
        refresh_token=str(refresh_token) if refresh_token is not None else None,
    )


def _require_auth(cl: SIClient) -> None:
    """Raise if the client has no access token."""
    if not cl.access_token:
        raise SIScorecardError(
            "This function requires an authenticated user. "
            "Call `sign_in()` first."
        )


def _with_session(
    cl: SIClient,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
) -> SIClient:
    """Return a new client carrying the given session tokens."""
    return client(
        supabase_url=cl.supabase_url,
        anon_key=cl.anon_key,
        access_token=access_token,
        refresh_token=refresh_token,
    )
