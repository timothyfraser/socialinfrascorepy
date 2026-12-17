"""Request submission and status tracking."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import pandas as pd

from socialinfrascorepy._client import SIClient
from socialinfrascorepy._http import perform
from socialinfrascorepy._utils import (
    SIScorecardError,
    _as_dataframe,
    _clamp_limit,
)


def submit_request(
    client: SIClient,
    geometry: Any,
    name: Optional[str] = None,
    display_name: Optional[str] = None,
    place_name: Optional[str] = None,
    country: str = "US",
    state: Optional[str] = None,
) -> Dict[str, Any]:
    """Submit a scorecard request for a new area.

    Validates geometry, checks fair-use limits, inserts bounds + location +
    request row, and triggers asynchronous processing -- all server-side via
    ``fn_submit_request`` in PostgreSQL.  Sites are drawn from Overture Maps
    open data.  Needs a signed-in client (accounts are free: see
    :func:`sign_up`).  Over a fair-use limit the error message says when to
    try again; :func:`get_remaining_queries` shows what is left.  The request is sent exactly once
    (never retried), so a failure cannot create a duplicate request.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client` authenticated
        with :func:`~socialinfrascorepy.sign_in`.
    geometry : dict or str
        GeoJSON geometry (Polygon or MultiPolygon, CRS 4326) as a Python
        dictionary or a GeoJSON string, such as the ``geometry`` column
        returned by :func:`get_boundary_by_location_id`.
    name : str, optional
        Short identifier for the polygon.
    display_name : str, optional
        User-facing polygon label.
    place_name : str, optional
        Place name metadata.
    country : str, default ``"US"``
        Country code or name.
    state : str, optional
        State / region metadata.

    Returns
    -------
    dict
        A dictionary with ``request``, ``bounds_id``, ``location_id``,
        ``required_queries``, and ``usage`` fields.

    Examples
    --------
    >>> geom = {
    ...     "type": "Polygon",
    ...     "coordinates": [[
    ...         [-122.32, 47.60], [-122.30, 47.60],
    ...         [-122.30, 47.62], [-122.32, 47.62],
    ...         [-122.32, 47.60],
    ...     ]],
    ... }
    >>> cli = si.client()
    >>> auth = si.sign_in(cli, "you@example.com", "your-password")  # doctest: +SKIP
    >>> result = si.submit_request(cli, geometry=geom, name="my-area")  # doctest: +SKIP
    """
    if isinstance(geometry, str):
        try:
            geometry_obj = json.loads(geometry)
        except ValueError:
            raise SIScorecardError("`geometry` is not valid GeoJSON text.")
    elif isinstance(geometry, dict):
        geometry_obj = geometry
    else:
        geometry_obj = json.loads(json.dumps(geometry))

    country_val = str(country).strip() if country and str(country).strip() else "US"

    payload: Dict[str, Any] = {
        "p_geometry_geojson": geometry_obj,
        "p_name": name,
        "p_display_name": display_name,
        "p_country": country_val,
        "p_state": str(state).strip() if state else None,
        "p_place_name": str(place_name).strip() if place_name else None,
    }

    data = perform(
        client,
        "/rest/v1/rpc/fn_submit_request",
        json=payload,
        auth=True,
        retry=False,
    )

    if isinstance(data, str):
        data = json.loads(data)
    return data


def get_request_status(
    client: SIClient,
    request_id: str,
) -> pd.DataFrame:
    """Get status of a submitted request.

    Row-level security restricts results to requests the authenticated
    user owns.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client` authenticated
        with :func:`~socialinfrascorepy.sign_in`.
    request_id : str
        Request UUID string.

    Returns
    -------
    pandas.DataFrame
        A single-row DataFrame with the request's columns (its ``id``,
        status and timestamps), or empty if not found.

    Examples
    --------
    >>> status = si.get_request_status(cli, result["request"]["id"])  # doctest: +SKIP
    """
    if not isinstance(request_id, str) or not request_id.strip():
        raise SIScorecardError("`request_id` must be a non-empty UUID string.")

    data = perform(
        client,
        "/rest/v1/requests",
        method="GET",
        params={
            "id": f"eq.{request_id.strip()}",
            "select": "*",
            "limit": 1,
        },
        auth=True,
        retry=True,
    )
    return _as_dataframe(data)


def get_requests(
    client: SIClient,
    limit: int = 100,
    offset: int = 0,
) -> pd.DataFrame:
    """Get request history for the current user.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client` authenticated
        with :func:`~socialinfrascorepy.sign_in`.
    limit : int, default 100
        Maximum rows (hard-capped at 500).
    offset : int, default 0
        Pagination offset.

    Returns
    -------
    pandas.DataFrame
        One row per request you submitted, with its ``id``, status and
        timestamps. Empty when you have submitted none.

    Examples
    --------
    >>> history = si.get_requests(cli)  # doctest: +SKIP
    """
    limit = _clamp_limit(limit, max_limit=500)
    offset = int(offset)
    if offset < 0:
        raise SIScorecardError("`offset` must be a non-negative integer.")

    data = perform(
        client,
        "/rest/v1/rpc/fn_get_user_requests",
        json={"p_limit": limit, "p_offset": offset},
        auth=True,
        retry=True,
    )
    return _as_dataframe(data)
