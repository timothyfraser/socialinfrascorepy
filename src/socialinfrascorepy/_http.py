"""The single HTTP choke point for the package.

Every request the package makes to Supabase (PostgREST, GoTrue) goes through
:func:`perform`; the one read of the open REST API goes through
:func:`get_public`.  No other module imports ``requests``.  That gives one place
to set headers, map errors, and swap the transport.

Browser (Pyodide / JupyterLite / Pyodide-based docs)
----------------------------------------------------
``requests`` cannot open sockets in the browser.  When this module is imported
under Pyodide (``sys.platform == "emscripten"``) it tries to import
``pyodide_http`` and call ``pyodide_http.patch_all()``, which reroutes
``requests`` through the browser's ``XMLHttpRequest``/``fetch``.  The browser
must therefore install it before importing this package::

    import micropip
    await micropip.install(["pyodide-http", "socialinfrascorepy"])

Supabase answers CORS for any origin when the anon key is sent, so reads,
sign-in and request submission all work from a web page.  ``pyodide-http`` is
**not** a dependency of the package; it is only needed in the browser.
"""

from __future__ import annotations

import sys
import time
from typing import Any, Dict, Mapping, Optional

import requests as _requests

from socialinfrascorepy._client import SIClient, _require_auth
from socialinfrascorepy._utils import (
    SIScorecardError,
    _add_common_headers,
    _parse_response,
)

#: Seconds to wait for Supabase before giving up.
DEFAULT_TIMEOUT = 60

_PYODIDE_PATCHED = False


def _patch_for_pyodide() -> bool:
    """Route ``requests`` through the browser when running under Pyodide.

    Returns ``True`` if the patch was applied.  Outside Pyodide this is a
    no-op; inside Pyodide without ``pyodide-http`` installed it leaves
    ``requests`` untouched (calls will then fail with a clear transport
    error).
    """
    global _PYODIDE_PATCHED
    if _PYODIDE_PATCHED:
        return True
    if sys.platform != "emscripten":
        return False
    try:
        import pyodide_http  # type: ignore[import-not-found]

        pyodide_http.patch_all()
    except ImportError:
        return False
    _PYODIDE_PATCHED = True
    return True


_patch_for_pyodide()


#: Seconds to pause between tries of a retried read (tests set this to 0).
RETRY_PAUSE = 1.0

#: Tries made for a read with ``retry=True`` (the first plus two more).
MAX_TRIES = 3

#: Statuses that mean "the gateway had a hiccup"; never 429 or anything else.
RETRY_STATUSES = (502, 503, 504)

#: Renew the access token when fewer than this many seconds are left.
RENEW_MARGIN = 60

#: Sign-in, sign-up, password reset and renewal: the publishable key is the
#: bearer, no renewal is attempted and nothing is retried.
_ANON_PATHS = ("/auth/v1/token", "/auth/v1/signup", "/auth/v1/recover")


def _is_anon_path(path: str) -> bool:
    """True for the account endpoints that must not carry or renew a token."""
    clean = "/" + path.lstrip("/")
    return any(clean.startswith(p) for p in _ANON_PATHS)


def _send(
    url: str,
    method: str,
    headers: Dict[str, str],
    json: Any,
    params: Optional[Mapping[str, Any]],
    retry: bool,
) -> Any:
    """Send one request, retrying a read on connection failure or 502/503/504."""
    tries = MAX_TRIES if retry else 1
    for attempt in range(1, tries + 1):
        last = attempt == tries
        try:
            resp = _requests.request(
                method.upper(),
                url,
                headers=headers,
                json=json,
                params=params,
                timeout=DEFAULT_TIMEOUT,
            )
        except _requests.Timeout as exc:  # never retried
            raise SIScorecardError(f"Request to {url} failed: {exc}") from exc
        except _requests.ConnectionError as exc:
            if last:
                raise SIScorecardError(f"Request to {url} failed: {exc}") from exc
            time.sleep(RETRY_PAUSE)
            continue
        except _requests.RequestException as exc:
            raise SIScorecardError(f"Request to {url} failed: {exc}") from exc

        if resp.status_code in RETRY_STATUSES and not last:
            time.sleep(RETRY_PAUSE)
            continue
        return _parse_response(resp)
    raise SIScorecardError(f"Request to {url} failed.")  # pragma: no cover


def get_public(url: str, params: Optional[Mapping[str, Any]] = None) -> Any:
    """GET an absolute URL of the open REST API, sending no credentials.

    Used for the public API, which needs no account and no key: the request
    carries no ``Authorization`` and no ``apikey`` header, even when the
    client is signed in. It is a read, so it is retried like any other read
    (up to twice on a connection failure or 502, 503, 504; never on 429), and
    errors raise :class:`~socialinfrascorepy.SIScorecardError` with the
    server's message and ``.status``.

    Parameters
    ----------
    url : str
        The full address, e.g. ``https://host/content/id/locations/7/sites/geojson``.
    params : mapping, optional
        Query-string parameters.

    Returns
    -------
    object
        The decoded JSON payload (``[]`` for an empty body).

    Examples
    --------
    >>> from socialinfrascorepy import _http
    >>> data = _http.get_public("https://example.com/health")  # doctest: +SKIP
    """
    return _send(
        url,
        "GET",
        {"Accept": "application/json"},
        None,
        params,
        retry=True,
    )


def _renew_if_needed(client: SIClient) -> None:
    """Renew the access token when it has under 60 s left (B6).

    Stores the new tokens in the client's session holder, so the caller's
    client object sees them. Raises when the renewal fails.
    """
    sess = client._session
    if not sess.access_token or not sess.refresh_token:
        return
    if sess.expires_at is None or sess.expires_at - time.time() >= RENEW_MARGIN:
        return

    url = f"{client.supabase_url}/auth/v1/token"
    try:
        data = _send(
            url,
            "POST",
            _add_common_headers(client, use_anon=True),
            {"refresh_token": sess.refresh_token},
            {"grant_type": "refresh_token"},
            retry=False,
        )
    except SIScorecardError as exc:
        raise SIScorecardError(
            "Your session has expired and could not be renewed "
            f"({exc}). Call sign_in(client(), email, password) again.",
            status_code=exc.status_code,
        ) from exc
    if not isinstance(data, dict) or not data.get("access_token"):
        raise SIScorecardError(
            "Your session has expired and could not be renewed. "
            "Call sign_in(client(), email, password) again."
        )
    sess.access_token = data["access_token"]
    sess.refresh_token = data.get("refresh_token") or sess.refresh_token
    try:
        sess.expires_at = time.time() + float(data.get("expires_in"))
    except (TypeError, ValueError):
        sess.expires_at = None


def perform(
    client: SIClient,
    path: str,
    method: str = "POST",
    json: Any = None,
    params: Optional[Mapping[str, Any]] = None,
    auth: bool = False,
    headers: Optional[Mapping[str, str]] = None,
    retry: bool = False,
) -> Any:
    """Send one request to the client's Supabase project.

    Parameters
    ----------
    client : SIClient
        Supplies the project URL, the ``apikey`` and the bearer token: the
        user's access token when the client holds one (renewed first when it
        has under 60 seconds left), otherwise the publishable key.
    path : str
        Path under the project URL, e.g. ``"/rest/v1/rpc/fn_scorecard_result_by_location_id"``.
    method : str, default ``"POST"``
        HTTP verb.
    json : object, optional
        JSON request body.
    params : mapping, optional
        Query-string parameters.
    auth : bool, default False
        When true the call needs a signed-in user: a signed-out client raises
        :class:`~socialinfrascorepy.SIScorecardError` (the "needs a signed-in
        account" message) before any network traffic.
    headers : mapping, optional
        Extra headers merged over the defaults, e.g.
        ``{"Accept": "application/geo+json"}``.
    retry : bool, default False
        For reads only. Retry up to twice (3 tries) on a connection failure or
        a 502, 503 or 504 reply, pausing ``RETRY_PAUSE`` seconds between
        tries. Never on a timeout, on 429 or any other status, and never for
        sign-in, sign-up, password reset or token renewal.

    Returns
    -------
    object
        The decoded JSON payload (``[]`` for an empty body).

    Raises
    ------
    SIScorecardError
        On HTTP status >= 400 (carrying the server's message, ``.status`` and,
        for a fair-use refusal, ``.retry_at``), when the request cannot be
        sent, or when a session cannot be renewed.

    Examples
    --------
    >>> from socialinfrascorepy import _http
    >>> rows = _http.perform(
    ...     si.client(), "/rest/v1/rpc/fn_scorecard_result_by_location_id",
    ...     json={"p_location_id": "000000000000018", "p_limit": 5, "p_offset": 0},
    ...     retry=True)  # doctest: +SKIP
    """
    if auth:
        _require_auth(client)

    anon_path = _is_anon_path(path)
    if not anon_path:
        _renew_if_needed(client)

    url = f"{client.supabase_url}/{path.lstrip('/')}"
    merged: Dict[str, str] = _add_common_headers(
        client, use_anon=anon_path, extra=headers
    )
    return _send(
        url, method, merged, json, params, retry=bool(retry) and not anon_path
    )
