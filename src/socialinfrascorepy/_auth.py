"""Authentication functions: sign-up, sign-in, password reset, account deletion."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from socialinfrascorepy._client import SIClient, _require_auth, _with_session
from socialinfrascorepy._http import perform
from socialinfrascorepy._utils import SIScorecardError

_CONFIRM_EMAIL = "Check your email to confirm your account, then call sign_in()."


def sign_up(
    client: SIClient,
    email: str,
    password: str,
    name: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a free account.

    Accounts are free. When the project asks for email confirmation, no
    session is returned: confirm the link in your email, then call
    :func:`sign_in`. When it does not, the reply carries a session and the
    client you passed is signed in straight away.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    email : str
        User email address.
    password : str
        User password.
    name : str, optional
        Display name stored in user metadata (``data.display_name``).

    Returns
    -------
    dict
        Keys ``client`` (the client you passed, now signed in when a session
        came back), ``session`` (tokens, or ``{}``), ``user``, ``data`` (the
        raw reply) and ``message`` (what to do next; when no session came
        back it says "Check your email to confirm your account, then call
        sign_in().").

    Examples
    --------
    >>> import socialinfrascorepy as si
    >>> cli = si.client()
    >>> res = si.sign_up(cli, "you@example.com", "strong-password",
    ...                  name="Your Name")  # doctest: +SKIP
    >>> print(res["message"])  # doctest: +SKIP
    """
    payload: Dict[str, Any] = {
        "email": str(email),
        "password": str(password),
    }
    if name and str(name).strip():
        payload["data"] = {"display_name": str(name)}

    data = perform(client, "/auth/v1/signup", json=payload)
    if not isinstance(data, dict):
        data = {}

    # The reply holds the session at the top level (or, on some servers, in
    # a nested ``session`` object); the user is the reply itself or ``user``.
    nested = data.get("session") if isinstance(data.get("session"), dict) else {}
    access_token = data.get("access_token") or nested.get("access_token")
    refresh_token = data.get("refresh_token") or nested.get("refresh_token")
    expires_in = data.get("expires_in") or nested.get("expires_in")
    user = data.get("user") if isinstance(data.get("user"), dict) else None
    if user is None and data.get("id"):
        user = {k: v for k, v in data.items() if k not in (
            "access_token", "refresh_token", "expires_in", "token_type")}

    if access_token:
        _with_session(
            client,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            email=str(email),
        )
        session = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": expires_in,
            "token_type": data.get("token_type") or nested.get("token_type"),
        }
        message = "Account created and signed in."
    else:
        session = {}
        message = _CONFIRM_EMAIL

    return {
        "client": client,
        "session": session,
        "user": user,
        "data": data,
        "message": message,
    }


def sign_in(
    client: SIClient,
    email: str,
    password: str,
) -> Dict[str, Any]:
    """Sign in with email and password.

    The tokens are stored on the *client* you pass, so that same object is
    signed in afterwards, and the access token is renewed for you when it is
    about to expire.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    email : str
        User email address.
    password : str
        User password.

    Returns
    -------
    dict
        Keys ``client`` (the same client, now signed in), ``session`` and
        ``data``.

    Examples
    --------
    >>> import socialinfrascorepy as si
    >>> cli = si.client()
    >>> auth = si.sign_in(cli, "you@example.com", "your-password")  # doctest: +SKIP
    >>> cli.access_token is not None  # doctest: +SKIP
    True
    """
    data = perform(
        client,
        "/auth/v1/token",
        json={"email": str(email), "password": str(password)},
        params={"grant_type": "password"},
    )
    if not isinstance(data, dict):
        data = {}

    _with_session(
        client,
        access_token=data.get("access_token"),
        refresh_token=data.get("refresh_token"),
        expires_in=data.get("expires_in"),
        email=str(email),
    )

    return {
        "client": client,
        "session": {
            "access_token": data.get("access_token"),
            "refresh_token": data.get("refresh_token"),
            "expires_in": data.get("expires_in"),
            "token_type": data.get("token_type"),
        },
        "data": data,
    }


def send_password_reset(
    client: SIClient, email: Optional[str] = None
) -> Dict[str, Any]:
    """Send a password-reset email.

    Works signed out when you give *email*. With no *email* it uses the
    signed-in user's address.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    email : str, optional
        Address to send the reset link to. Required when signed out.

    Returns
    -------
    dict
        Parsed response payload from Supabase auth.

    Raises
    ------
    SIScorecardError
        If *email* is missing and the client is signed out (the message names
        ``email``), or the signed-in user's address cannot be found.

    Examples
    --------
    >>> import socialinfrascorepy as si
    >>> si.send_password_reset(si.client(), email="you@example.com")  # doctest: +SKIP
    """
    if email is not None and str(email).strip():
        target = str(email).strip()
    else:
        if not client.access_token:
            raise SIScorecardError(
                "Give the `email` to send the reset link to, "
                "or sign in first with sign_in()."
            )
        target = client.email
        if not target:
            user = perform(client, "/auth/v1/user", method="GET", auth=True)
            found = user.get("email") if isinstance(user, dict) else None
            if not found or not isinstance(found, str) or not found.strip():
                raise SIScorecardError(
                    "Could not find your account email; "
                    "give it as `email`."
                )
            target = found.strip()

    return perform(client, "/auth/v1/recover", json={"email": target})


def delete_account(client: SIClient) -> Dict[str, Any]:
    """Delete the currently signed-in account.

    **This cannot be undone.** The account is removed for good. Calls the
    ``fn_delete_account`` Supabase RPC which initiates account deletion via
    the Auth Admin API server-side.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client` signed in with
        :func:`sign_in`.

    Returns
    -------
    dict
        A dictionary with ``status``, ``user_id``, and ``message``.

    Examples
    --------
    >>> import socialinfrascorepy as si
    >>> cli = si.client()
    >>> auth = si.sign_in(cli, "you@example.com", "your-password")  # doctest: +SKIP
    >>> si.delete_account(cli)  # permanent; cannot be undone  # doctest: +SKIP
    """
    _require_auth(client)

    data = perform(
        client,
        "/rest/v1/rpc/fn_delete_account",
        json={},
        auth=True,
    )

    if isinstance(data, str):
        data = json.loads(data)
    return data
