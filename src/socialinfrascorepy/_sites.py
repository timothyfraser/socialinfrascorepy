"""Site retrieval for a location."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from urllib.parse import quote

import pandas as pd

from socialinfrascorepy._client import SIClient
from socialinfrascorepy._http import get_public
from socialinfrascorepy._utils import SIScorecardError

_SITE_COLUMNS = [
    "place_id",
    "name",
    "type",
    "sources",
    "longitude",
    "latitude",
]

_NAN = float("nan")


def _coordinates(geom: Any) -> Any:
    """Return ``(longitude, latitude)`` of a GeoJSON Point, else ``(nan, nan)``."""
    if isinstance(geom, dict) and geom.get("type") == "Point":
        coords = geom.get("coordinates")
        if isinstance(coords, (list, tuple)) and len(coords) >= 2:
            try:
                return float(coords[0]), float(coords[1])
            except (TypeError, ValueError):
                pass
    return _NAN, _NAN


def _sites_rows(data: Any) -> List[Dict[str, Any]]:
    """Flatten a GeoJSON FeatureCollection of sites into row dicts."""
    features = data.get("features") if isinstance(data, dict) else None
    rows: List[Dict[str, Any]] = []
    for feat in features or []:
        if not isinstance(feat, dict):
            continue
        props = feat.get("properties")
        if not isinstance(props, dict):
            props = {}
        lon, lat = _coordinates(feat.get("geometry"))
        rows.append(
            {
                "place_id": props.get("place_id"),
                "name": props.get("name"),
                "type": props.get("type"),
                "sources": props.get("sources"),
                "longitude": lon,
                "latitude": lat,
            }
        )
    return rows


def get_sites(
    client: SIClient,
    location_id: str,
    limit: Optional[int] = None,
) -> pd.DataFrame:
    """Get the social-infrastructure sites of a location.

    One row per real-world site: the same sites the scorecard grade counts. A
    place that more than one data provider lists appears once, and
    ``sources`` says which provider listed it, or both. The sites are read
    from the open REST API in one request; no account or sign-in is needed.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`. Its ``api_url`` says
        where the sites are read from.
    location_id : str
        Location identifier from ``public.location.location_id``.
    limit : int, optional
        Maximum rows to return (the first *limit* sites, in the order served).
        ``None`` (the default) returns every site.

    Returns
    -------
    pandas.DataFrame
        One row per site, with the columns ``place_id``, ``name``, ``type``,
        ``sources`` (the provider that listed the site, or both names joined
        by ``+``), ``longitude`` and ``latitude`` (floats from the site's
        point; ``NaN`` when a site has no point). There is no ``geometry``
        column. Empty (with these columns) when the location has no sites.

    Raises
    ------
    SIScorecardError
        With ``status`` 400 for a malformed ``location_id`` and 404 for an
        unknown location, carrying the server's message.

    Examples
    --------
    >>> cli = si.client()
    >>> sites = si.get_sites(cli, location_id="000000000000020")  # doctest: +SKIP
    >>> sites[["name", "type", "sources", "longitude", "latitude"]].head()  # doctest: +SKIP
    """
    if not isinstance(location_id, str) or not location_id.strip():
        raise SIScorecardError("`location_id` must be a non-empty string.")
    if limit is not None:
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            raise SIScorecardError("`limit` must be a positive integer or None.")
        if limit < 1:
            raise SIScorecardError("`limit` must be a positive integer or None.")

    url = f"{client.api_url}/locations/{quote(location_id.strip(), safe='')}/sites/geojson"
    rows = _sites_rows(get_public(url))
    if limit is not None:
        rows = rows[:limit]
    return pd.DataFrame(rows, columns=_SITE_COLUMNS)
