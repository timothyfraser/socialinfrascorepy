"""Client object for the Social Infrastructure Scorecard API."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional, Tuple

from socialinfrascorepy._utils import SIScorecardError

# Public by design: the URL and the publishable (anon) key are already shipped
# in the scorecard web bundle, and row level security protects the data. The
# SI_SUPABASE_* environment variables only override them (testing, self-hosting).
# Never rotate this key without a package release first: installed copies carry it.
PUBLIC_SUPABASE_URL = "https://annuvayiqynyksnzkpoy.supabase.co"
PUBLIC_SUPABASE_ANON_KEY = "sb_publishable_SS0DtvFh990Zcj-6q7t4nw_VRdCF_Vb"

# 0.2.x names, kept as aliases.
DEFAULT_SUPABASE_URL = PUBLIC_SUPABASE_URL
DEFAULT_ANON_KEY = PUBLIC_SUPABASE_ANON_KEY


def _env(name: str) -> str:
    """Return the environment variable *name*, stripped, or ``""``."""
    return os.environ.get(name, "").strip()


def _legacy_pair() -> Tuple[str, str]:
    """Return the 0.2.x ``SUPABASE_URL`` / ``SUPABASE_ANON_KEY`` pair.

    Both are returned only when **both** are set and non-empty. People often
    have one of these set for another project; mixing one project's address
    with another's key fails confusingly, so a lone variable is ignored.
    """
    url = _env("SUPABASE_URL")
    key = _env("SUPABASE_ANON_KEY")
    if url and key:
        return url, key
    return "", ""


def _default_url() -> str:
    """Resolve the project URL when no argument is given.

    Order: ``SI_SUPABASE_URL``; then ``SUPABASE_URL`` when both legacy
    variables are set; then the public scorecard project.
    """
    return _env("SI_SUPABASE_URL") or _legacy_pair()[0] or PUBLIC_SUPABASE_URL


def _default_key() -> str:
    """Resolve the publishable key when no argument is given.

    Order: ``SI_SUPABASE_ANON_KEY``; then ``SUPABASE_ANON_KEY`` when both
    legacy variables are set; then the public publishable key.
    """
    return (
        _env("SI_SUPABASE_ANON_KEY")
        or _legacy_pair()[1]
        or PUBLIC_SUPABASE_ANON_KEY
    )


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
    scorecard project. The URL and the publishable (anon) key are public by
    design and built in. Row level security protects the data; you still
    need ``sign_in()`` for anything that is not public.

    For testing or self-hosting, point the package elsewhere with the
    environment variables ``SI_SUPABASE_URL`` and ``SI_SUPABASE_ANON_KEY``, or
    pass the arguments directly. The 0.2.x names ``SUPABASE_URL`` and
    ``SUPABASE_ANON_KEY`` are still read, but only when **both** are set.

    Parameters
    ----------
    supabase_url : str, optional
        Supabase project URL. Precedence: this argument, then
        ``SI_SUPABASE_URL``, then ``SUPABASE_URL`` (only when
        ``SUPABASE_ANON_KEY`` is also set), then the public scorecard project.
    anon_key : str, optional
        Supabase publishable API key. Precedence: this argument, then
        ``SI_SUPABASE_ANON_KEY``, then ``SUPABASE_ANON_KEY`` (only when
        ``SUPABASE_URL`` is also set), then the public publishable key. Never
        pass a service-role or secret key.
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
        If *supabase_url* or *anon_key* is passed explicitly but is empty.

    Examples
    --------
    >>> import socialinfrascorepy as si
    >>> cli = si.client()
    """
    if supabase_url is None:
        supabase_url = _default_url()
    if anon_key is None:
        anon_key = _default_key()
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
