"""Site retrieval for a location."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import pandas as pd

from socialinfrascorepy._client import SIClient
from socialinfrascorepy._http import perform
from socialinfrascorepy._utils import SIScorecardError, _as_dataframe

#: Seconds to pause between pages (tests set this to 0).
PAGE_PAUSE = 0.1

#: Rows per request (the server's page cap).
_PAGE_SIZE = 1000

_SITE_COLUMNS = [
    "id",
    "location_id",
    "name",
    "type",
    "source_id",
    "source_confidence",
    "longitude",
    "latitude",
]


def _sites_rows(data: Any) -> List[Dict[str, Any]]:
    """Flatten a GeoJSON FeatureCollection of sites into row dicts."""
    if isinstance(data, dict) and data.get("type") == "FeatureCollection":
        rows: List[Dict[str, Any]] = []
        for feat in data.get("features") or []:
            row = dict(feat.get("properties") or {})
            geom = feat.get("geometry") or {}
            coords = geom.get("coordinates") if isinstance(geom, dict) else None
            if coords and len(coords) >= 2:
                row["longitude"], row["latitude"] = coords[0], coords[1]
            else:
                row["longitude"], row["latitude"] = None, None
            rows.append(row)
        return rows
    if isinstance(data, list):
        return [dict(r) for r in data]
    return []


def get_sites(
    client: SIClient,
    location_id: str,
    limit: Optional[int] = None,
) -> pd.DataFrame:
    """Get social-infrastructure sites for a location.

    No sign-in is needed. Sites are read in pages of 1,000 (ordered by
    ``id``) until all of them, or *limit* of them, are returned.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    location_id : str
        Location identifier from ``public.location.location_id``.
    limit : int, optional
        Maximum rows to return. ``None`` (the default) returns every site.

    Returns
    -------
    pandas.DataFrame
        One row per site, including ``id``, ``name``, ``type``,
        ``source_id`` and ``source_confidence`` (Overture's 0 to 1
        confidence that the place exists; sites from older, non-Overture
        sources have none), plus ``longitude`` and ``latitude`` taken from
        the site's point. There is no ``geometry`` column. Empty (with
        these columns) when the location has no sites.

    Examples
    --------
    >>> cli = si.client()
    >>> sites = si.get_sites(cli, location_id="000000000000020", limit=2000)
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

    rows: List[Dict[str, Any]] = []
    offset = 0
    while True:
        left = _PAGE_SIZE if limit is None else limit - len(rows)
        ask = min(_PAGE_SIZE, left)
        data = perform(
            client,
            "/rest/v1/sites",
            method="GET",
            params={
                "location_id": f"eq.{location_id.strip()}",
                "order": "id",
                "limit": ask,
                "offset": offset,
            },
            headers={"Accept": "application/geo+json"},
            auth=False,
            retry=True,
        )
        page = _sites_rows(data)
        rows.extend(page)
        offset += len(page)
        if len(page) < ask or (limit is not None and len(rows) >= limit):
            break
        time.sleep(PAGE_PAUSE)

    if not rows:
        return pd.DataFrame(columns=_SITE_COLUMNS)
    return _as_dataframe(rows)
