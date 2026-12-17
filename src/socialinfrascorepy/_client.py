"""Client object for the Social Infrastructure Scorecard API."""

from __future__ import annotations

import os
import time
from typing import Optional, Tuple

from socialinfrascorepy._utils import SIScorecardError

# Public by design: the URL and the publishable (anon) key are already shipped
# in the scorecard web bundle, and row level security protects the data. The
# SI_SUPABASE_* environment variables only override them (testing, self-hosting).
# Never rotate this key without a package release first: installed copies carry it.
PUBLIC_SUPABASE_URL = "https://annuvayiqynyksnzkpoy.supabase.co"
PUBLIC_SUPABASE_ANON_KEY = "sb_publishable_SS0DtvFh990Zcj-6q7t4nw_VRdCF_Vb"

# The open REST API (no account, no key). ``SI_API_URL`` only overrides it.
PUBLIC_API_URL = (
    "https://socialinfrastructure.info/content/7194022a-1e64-433b-894c-f992d5ca5aca"
)

# 0.2.x names, kept as aliases.
DEFAULT_SUPABASE_URL = PUBLIC_SUPABASE_URL
DEFAULT_ANON_KEY = PUBLIC_SUPABASE_ANON_KEY


def _env(name: str) -> str:
    """Return the environment variable *name*, stripped, or ``""``."""
    return os.environ.get(name, "").strip()


def _legacy_pair() -> Tuple[str, str]:
    """Return the 0.2.x ``SUPABASE_URL`` / ``SUPABASE_ANON_KEY`` pair.

    Both are returned only when **both** are set and non-empty, and only when
    neither ``SI_SUPABASE_URL`` nor ``SI_SUPABASE_ANON_KEY`` is set. People
    often have the legacy names set for another project; mixing one project's
    address with another's key fails confusingly, so a lone variable is
    ignored, and once either ``SI_`` variable is set the legacy pair is
    ignored completely (never mix sources).
    """
    if _env("SI_SUPABASE_URL") or _env("SI_SUPABASE_ANON_KEY"):
        return "", ""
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


def _default_api_url() -> str:
    """Resolve the open REST API address when no argument is given.

    Order: ``SI_API_URL`` (when set and non-empty); then the public API.
    """
    return _env("SI_API_URL") or PUBLIC_API_URL


class _Session:
    """Mutable holder for the signed-in session, shared by a client's copies.

    ``sign_in()`` fills it and the automatic renewal (B6) updates it, so the
    caller's own client object always sees the newest token.
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        expires_at: Optional[float] = None,
        email: Optional[str] = None,
    ):
        self.access_token = access_token
        self.refresh_token = refresh_token
        #: Unix time when the access token stops working; ``None`` = unknown.
        self.expires_at = expires_at
        self.email = email


class SIClient:
    """Configuration and session object used by every API call.

    The address and keys never change. The session (tokens) is held in a
    small mutable holder, so signing in or an automatic token renewal is
    visible through the client object you already hold.

    Attributes
    ----------
    supabase_url : str
        Supabase project URL (e.g. ``https://project.supabase.co``).
    anon_key : str
        Supabase anon / publishable API key.
    access_token : str or None
        Authenticated access token (read from the session).
    refresh_token : str or None
        Refresh token (read from the session).
    email : str or None
        Email of the signed-in user, when known.
    api_url : str
        Address of the open REST API, which ``get_sites()`` reads.
    """

    __slots__ = ("supabase_url", "anon_key", "api_url", "_session")

    def __init__(
        self,
        supabase_url: str,
        anon_key: str,
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
        session: Optional[_Session] = None,
        api_url: Optional[str] = None,
    ):
        object.__setattr__(self, "supabase_url", supabase_url)
        object.__setattr__(self, "anon_key", anon_key)
        object.__setattr__(
            self, "api_url", (api_url or PUBLIC_API_URL).rstrip("/")
        )
        if session is None:
            session = _Session(access_token, refresh_token)
        object.__setattr__(self, "_session", session)

    def __setattr__(self, name, value):
        raise AttributeError(
            f"SIClient is read-only; cannot set {name!r}. "
            "Use sign_in() to start a session."
        )

    @property
    def access_token(self) -> Optional[str]:
        """The current access token, or ``None`` when signed out."""
        return self._session.access_token

    @property
    def refresh_token(self) -> Optional[str]:
        """The current refresh token, or ``None`` when signed out."""
        return self._session.refresh_token

    @property
    def email(self) -> Optional[str]:
        """Email of the signed-in user, or ``None`` when unknown."""
        return self._session.email

    def __eq__(self, other):
        if not isinstance(other, SIClient):
            return NotImplemented
        return (
            self.supabase_url == other.supabase_url
            and self.anon_key == other.anon_key
            and self.api_url == other.api_url
            and self.access_token == other.access_token
            and self.refresh_token == other.refresh_token
        )

    __hash__ = None  # mutable session: not hashable

    def __repr__(self) -> str:
        state = "signed in" if self.access_token else "signed out"
        return (
            f"SIClient(supabase_url={self.supabase_url!r}, "
            f"api_url={self.api_url!r}, {state})"
        )


def client(
    supabase_url: Optional[str] = None,
    anon_key: Optional[str] = None,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
    api_url: Optional[str] = None,
) -> SIClient:
    """Create a socialinfrascorepy API client.

    No setup is needed: with no arguments the client points at the public
    scorecard project. The URL and the publishable (anon) key are public by
    design and built in. Row level security protects the data; you still
    need ``sign_in()`` for anything that is not public.

    For testing or self-hosting, point the package elsewhere with the
    environment variables ``SI_SUPABASE_URL`` and ``SI_SUPABASE_ANON_KEY``, or
    pass the arguments directly. The 0.2.x names ``SUPABASE_URL`` and
    ``SUPABASE_ANON_KEY`` are still read, but only when **both** are set and
    neither ``SI_`` variable is set: once either ``SI_`` variable is set the
    legacy pair is ignored completely, so sources are never mixed.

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
    api_url : str, optional
        Address of the open REST API, which :func:`~socialinfrascorepy.get_sites`
        reads (no account or key). Precedence: this argument, then
        ``SI_API_URL`` (when set and non-empty), then the public scorecard API.

    Returns
    -------
    SIClient
        A client object passed to all other package functions.

    Raises
    ------
    SIScorecardError
        If *supabase_url*, *anon_key* or *api_url* is passed explicitly but is
        empty.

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
    if api_url is None:
        api_url = _default_api_url()
    if not isinstance(api_url, str) or not api_url.strip():
        raise SIScorecardError("`api_url` must be a non-empty string.")

    return SIClient(
        supabase_url=supabase_url.strip().rstrip("/"),
        anon_key=anon_key.strip(),
        access_token=str(access_token) if access_token is not None else None,
        refresh_token=str(refresh_token) if refresh_token is not None else None,
        api_url=api_url.strip().rstrip("/"),
    )


#: The one message for every call that needs an account (B2).
SIGNED_OUT_MESSAGE = (
    "This needs a signed-in account. Accounts are free: call sign_up() once, "
    "then sign_in(client(), email, password)."
)


def _require_auth(cl: SIClient) -> None:
    """Raise the B2 message if the client has no access token."""
    if not cl.access_token:
        raise SIScorecardError(SIGNED_OUT_MESSAGE)


def _with_session(
    cl: SIClient,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
    expires_in: Optional[float] = None,
    email: Optional[str] = None,
) -> SIClient:
    """Store the given session in the client's own session holder.

    The holder is shared, so the caller's client object sees the new tokens.
    Returns *cl* itself.
    """
    sess = cl._session
    sess.access_token = access_token
    sess.refresh_token = refresh_token
    try:
        sess.expires_at = time.time() + float(expires_in) if expires_in else None
    except (TypeError, ValueError):
        sess.expires_at = None
    if email:
        sess.email = email
    return cl
