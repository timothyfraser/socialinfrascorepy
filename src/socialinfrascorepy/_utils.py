"""Internal helpers shared across all modules."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional

import pandas as pd


class SIScorecardError(Exception):
    """Raised when a Supabase API call returns an error.

    Attributes
    ----------
    status : int or None
        HTTP status code of the failing response, when there was one.
    status_code : int or None
        The same value as ``status`` (kept for 0.2.x code).
    retry_at : datetime.datetime or None
        For a fair-use refusal (HTTP 429): the timezone-aware UTC time after
        which the call may be tried again.

    Examples
    --------
    >>> try:
    ...     si.get_usage(si.client())
    ... except si.SIScorecardError as err:
    ...     print(err.status)
    """

    def __init__(
        self,
        message: str = "",
        status_code: Optional[int] = None,
        retry_at: Optional[datetime] = None,
    ):
        super().__init__(message)
        self.status = status_code
        self.status_code = status_code
        self.retry_at = retry_at


_RETRY_AT = re.compile(r"retry_at=\s*([0-9][0-9T:.+\-Z]*)")


def _parse_retry_at(hint: Any) -> Optional[datetime]:
    """Read ``retry_at=<ISO UTC time>`` from an error ``hint``.

    Returns an aware ``datetime`` or ``None`` when the hint has no usable time.
    """
    if not isinstance(hint, str):
        return None
    found = _RETRY_AT.search(hint)
    if not found:
        return None
    text = found.group(1).rstrip(".:")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    # Python < 3.11 accepts only 3 or 6 fractional digits.
    text = re.sub(
        r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], text, count=1
    )
    try:
        when = datetime.fromisoformat(text)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when


def _clamp_limit(limit: Any, max_limit: int = 1000) -> int:
    """Coerce *limit* to an integer in ``[1, max_limit]``."""
    if max_limit < 1:
        raise ValueError("`max_limit` must be a positive integer.")
    try:
        lim = int(limit)
    except (TypeError, ValueError):
        lim = 1
    return max(1, min(lim, max_limit))


def _add_common_headers(
    client: Any,
    *,
    use_anon: bool = False,
    extra: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Build the headers dict used by every Supabase request.

    Parameters
    ----------
    client : SIClient
        Active client object.
    use_anon : bool
        If ``True`` the publishable key is the bearer even when the client
        holds a token (sign-in, sign-up, renewal). Otherwise the user's access
        token is the bearer when there is one, else the publishable key.
    extra : mapping, optional
        Headers merged over the defaults.

    Returns
    -------
    dict
        HTTP headers.
    """
    headers: Dict[str, str] = {
        "apikey": client.anon_key,
        "Content-Type": "application/json",
    }
    token = None if use_anon else client.access_token
    headers["Authorization"] = f"Bearer {token or client.anon_key}"
    if extra:
        headers.update({str(k): str(v) for k, v in extra.items()})
    return headers


def _error_message(body: Mapping[str, Any]) -> str:
    """Pick the message from an error body: message, msg, error_description, error."""
    for key in ("message", "msg", "error_description", "error"):
        value = body.get(key)
        if value:
            return str(value)
    return ""


def _parse_response(resp: Any) -> Any:
    """Decode a Supabase response, raising on HTTP errors.

    Parameters
    ----------
    resp : Response
        The raw HTTP response from :func:`socialinfrascorepy._http.perform`.

    Returns
    -------
    Any
        Parsed JSON payload (list, dict, or scalar).

    Raises
    ------
    SIScorecardError
        When the HTTP status code is >= 400.
    """
    if resp.status_code >= 400:
        try:
            body = resp.json()
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        # PostgREST uses "message"; GoTrue uses "msg" / "error_description".
        msg = _error_message(body) or resp.text or f"HTTP {resp.status_code}"
        retry_at = _parse_retry_at(body.get("hint"))
        if retry_at is not None:
            local = retry_at.astimezone().strftime("%Y-%m-%d %H:%M %Z").strip()
            msg = f"{msg.rstrip()} Try again after {local}."
        raise SIScorecardError(
            str(msg), status_code=resp.status_code, retry_at=retry_at
        )

    if not resp.text:
        return []
    try:
        return resp.json()
    except ValueError:
        return []


def _as_dataframe(data: Any) -> pd.DataFrame:
    """Convert a Supabase JSON payload to a :class:`pandas.DataFrame`.

    Parameters
    ----------
    data : Any
        Parsed JSON — typically a list of dicts, a single dict, or an
        empty structure.

    Returns
    -------
    pandas.DataFrame
    """
    if data is None:
        return pd.DataFrame()
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, list):
        if len(data) == 0:
            return pd.DataFrame()
        return pd.DataFrame(data)
    if isinstance(data, dict):
        return pd.DataFrame([data])
    return pd.DataFrame({"value": [data]})
