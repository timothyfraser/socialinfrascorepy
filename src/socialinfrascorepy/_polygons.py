"""Polygon / boundary lookup functions.

These are reads: they work with no account.  Boundary shapes are requested as
GeoJSON (``Accept: application/geo+json``) and returned with ``geometry`` as a
GeoJSON string, because the database otherwise answers with hex WKB.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

import pandas as pd

from socialinfrascorepy._client import SIClient
from socialinfrascorepy._http import perform
from socialinfrascorepy._place_aliases import _alias_for
from socialinfrascorepy._utils import (
    SIScorecardError,
    _as_dataframe,
    _clamp_limit,
)

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}"
    r"-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$"
)

_GEOJSON_HEADERS = {"Accept": "application/geo+json"}

_BOUNDARY_COLUMNS = [
    "location_id",
    "area_type",
    "area_id",
    "bounds_id",
    "name",
    "display_name",
    "osm_id",
    "geometry",
]

_SEARCH_COLUMNS = [
    "location_id",
    "area_type",
    "area_id",
    "place_name",
    "country",
    "state",
]


def _normalize_opt_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _boundary_frame(data: Any) -> pd.DataFrame:
    """Turn a GeoJSON FeatureCollection into a boundary DataFrame.

    ``geometry`` is each feature's geometry as a GeoJSON string.
    """
    if isinstance(data, dict) and data.get("type") == "FeatureCollection":
        rows: List[Dict[str, Any]] = []
        for feat in data.get("features") or []:
            row = dict(feat.get("properties") or {})
            geom = feat.get("geometry")
            row["geometry"] = json.dumps(geom) if geom is not None else None
            rows.append(row)
        if not rows:
            return pd.DataFrame(columns=_BOUNDARY_COLUMNS)
        return pd.DataFrame(rows)
    return _as_dataframe(data)


def _same_text(a: Optional[str], b: Optional[str]) -> bool:
    return a is None or b is None or a.strip().lower() == b.strip().lower()


def _alias_if_allowed(
    text: str, country: Optional[str], state: Optional[str]
) -> Optional[Dict[str, str]]:
    """The alias for *text* unless the country / state filter rules it out."""
    alias = _alias_for(text)
    if alias is None:
        return None
    if not _same_text(_normalize_opt_text(country), alias["country"]):
        return None
    if not _same_text(_normalize_opt_text(state), alias["state"]):
        return None
    return alias


# -- internal implementations ------------------------------------------------


def _si_get_polygon_by_location_id(
    client: SIClient, location_id: str
) -> pd.DataFrame:
    if not isinstance(location_id, str) or not location_id.strip():
        raise SIScorecardError("`location_id` must be a non-empty string.")

    data = perform(
        client,
        "/rest/v1/rpc/fn_bounds_by_location_id",
        json={"p_location_id": location_id.strip()},
        headers=_GEOJSON_HEADERS,
        auth=False,
        retry=True,
    )
    return _boundary_frame(data)


def _si_get_polygon_by_area_id(client: SIClient, area_id: str) -> pd.DataFrame:
    area_id = str(area_id).strip()
    if not area_id:
        raise SIScorecardError("`area_id` must be a non-empty UUID string.")
    if not _UUID_RE.match(area_id):
        raise SIScorecardError("`area_id` must be a valid UUID string.")

    data = perform(
        client,
        "/rest/v1/rpc/fn_bounds_by_area_id",
        json={"p_area_id": area_id},
        headers=_GEOJSON_HEADERS,
        auth=False,
        retry=True,
    )
    return _boundary_frame(data)


def _si_lookup_by_place_name(
    client: SIClient,
    place_name: str,
    country: Optional[str],
    state: Optional[str],
    limit: int,
) -> List[Dict[str, Any]]:
    data = perform(
        client,
        "/rest/v1/rpc/fn_location_lookup_by_place_name",
        json={
            "p_place_name": place_name,
            "p_country": _normalize_opt_text(country),
            "p_state": _normalize_opt_text(state),
            "p_limit": limit,
        },
        auth=False,
        retry=True,
    )
    if isinstance(data, dict):
        return [data]
    return list(data) if isinstance(data, list) else []


def _si_search_locations(
    client: SIClient,
    place_name: str,
    country: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = 5,
) -> pd.DataFrame:
    place_name = str(place_name).strip()
    if not place_name:
        raise SIScorecardError("`place_name` must be a non-empty string.")
    limit = _clamp_limit(limit, max_limit=5)

    rows: List[Dict[str, Any]] = []

    # Names stored differently in the database: match by id (see _place_aliases).
    alias = _alias_if_allowed(place_name, country, state)
    if alias is not None:
        found = _si_get_polygon_by_location_id(client, alias["location_id"])
        if not found.empty:
            first = found.iloc[0]
            rows.append(
                {
                    "location_id": alias["location_id"],
                    "area_type": first.get("area_type"),
                    "area_id": first.get("area_id"),
                    "place_name": alias["place_name"],
                    "country": alias["country"],
                    "state": alias["state"],
                }
            )

    seen = {r["location_id"] for r in rows}
    for r in _si_lookup_by_place_name(client, place_name, country, state, limit):
        if r.get("location_id") not in seen:
            rows.append(r)
            seen.add(r.get("location_id"))

    # Official places (ids not starting with USR) before user-drawn ones.
    rows.sort(key=lambda r: str(r.get("location_id") or "").startswith("USR"))
    rows = rows[:limit]
    if not rows:
        return pd.DataFrame(columns=_SEARCH_COLUMNS)
    return pd.DataFrame(rows)


def _si_get_polygon_by_place_name(
    client: SIClient,
    place_name: str,
    country: Optional[str] = None,
    state: Optional[str] = None,
) -> pd.DataFrame:
    place_name = str(place_name).strip()
    if not place_name:
        raise SIScorecardError("`place_name` must be a non-empty string.")

    alias = _alias_if_allowed(place_name, country, state)
    if alias is not None:
        return _si_get_polygon_by_location_id(client, alias["location_id"])

    data = perform(
        client,
        "/rest/v1/rpc/fn_bounds_by_place_name",
        json={
            "p_place_name": place_name,
            "p_country": _normalize_opt_text(country),
            "p_state": _normalize_opt_text(state),
        },
        headers=_GEOJSON_HEADERS,
        auth=False,
        retry=True,
    )
    return _boundary_frame(data)


# -- public wrappers (match R package names) ---------------------------------


def search_locations(
    client: SIClient,
    query: str,
    country: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = 5,
) -> pd.DataFrame:
    """Search for locations by place name.

    No sign-in is needed. A few places are stored under a different name in
    the database (Los Angeles is stored as "La"); those are found by id, so
    typing the usual name works. Official places come before places users
    drew themselves (ids starting with ``USR``).

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    query : str
        Place name to search.
    country : str, optional
        Country filter.
    state : str, optional
        State / region filter.
    limit : int, default 5
        Maximum rows to return (hard-capped at 5).

    Returns
    -------
    pandas.DataFrame
        One row per match with columns ``location_id``, ``area_type``,
        ``area_id``, ``place_name``, ``country`` and ``state``. Empty when
        nothing matches.

    Examples
    --------
    >>> cli = si.client()
    >>> candidates = si.search_locations(cli, query="Ithaca")
    >>> candidates["location_id"].iloc[0]  # the id to use in the other reads
    """
    return _si_search_locations(
        client, place_name=query, country=country, state=state, limit=limit
    )


def get_boundary_by_location_id(
    client: SIClient, location_id: str
) -> pd.DataFrame:
    """Get boundary by location ID.

    No sign-in is needed.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    location_id : str
        Location identifier from ``public.location.location_id``.

    Returns
    -------
    pandas.DataFrame
        A single-row DataFrame with ``location_id``, ``area_type``,
        ``area_id``, ``bounds_id``, ``name``, ``display_name`` and
        ``geometry``. ``geometry`` is the boundary as a GeoJSON string
        (``json.loads()`` it, or pass it to ``submit_request()``). Empty
        when not found.

    Examples
    --------
    >>> cli = si.client()
    >>> boundary = si.get_boundary_by_location_id(cli, "000000000000020")
    """
    return _si_get_polygon_by_location_id(client, location_id)


def get_boundary_by_area_id(client: SIClient, area_id: str) -> pd.DataFrame:
    """Get boundary by area ID.

    No sign-in is needed.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    area_id : str
        UUID area identifier from ``public.location.area_id``.

    Returns
    -------
    pandas.DataFrame
        A single-row DataFrame with the same columns as
        :func:`get_boundary_by_location_id` (``geometry`` is a GeoJSON
        string), or empty if not found.

    Raises
    ------
    SIScorecardError
        If *area_id* is not a valid UUID.

    Examples
    --------
    >>> cli = si.client()
    >>> boundary = si.get_boundary_by_area_id(
    ...     cli, "123e4567-e89b-42d3-a456-426614174000"
    ... )
    """
    return _si_get_polygon_by_area_id(client, area_id)


def get_boundary_by_place_name(
    client: SIClient,
    query: str,
    country: Optional[str] = None,
    state: Optional[str] = None,
) -> pd.DataFrame:
    """Get boundary by place name.

    Resolves a single boundary polygon from a place name. No sign-in is
    needed. Places stored under a different name (see
    :func:`search_locations`) are resolved by id.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    query : str
        Place name to resolve.
    country : str, optional
        Country filter.
    state : str, optional
        State / region filter.

    Returns
    -------
    pandas.DataFrame
        A single-row DataFrame with the same columns as
        :func:`get_boundary_by_location_id` (``geometry`` is a GeoJSON
        string), or empty if not found.

    Examples
    --------
    >>> cli = si.client()
    >>> boundary = si.get_boundary_by_place_name(cli, query="Los Angeles")
    """
    return _si_get_polygon_by_place_name(
        client, place_name=query, country=country, state=state
    )
