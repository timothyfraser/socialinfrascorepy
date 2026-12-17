"""Scorecard retrieval."""

from __future__ import annotations

import pandas as pd

from socialinfrascorepy._client import SIClient
from socialinfrascorepy._http import perform
from socialinfrascorepy._utils import (
    SIScorecardError,
    _as_dataframe,
    _clamp_limit,
)


def get_scorecard(
    client: SIClient,
    location_id: str,
    limit: int = 100,
    offset: int = 0,
) -> pd.DataFrame:
    """Get scorecard results for a location.

    No sign-in is needed. Find the ``location_id`` with
    :func:`search_locations`.

    Parameters
    ----------
    client : SIClient
        A client from :func:`~socialinfrascorepy.client`.
    location_id : str
        Location ID for the scorecard lookup.
    limit : int, default 100
        Maximum rows to return (hard-capped at 100).
    offset : int, default 0
        Pagination offset.

    Returns
    -------
    pandas.DataFrame
        Scorecard result rows with density, diversity, dispersion, and
        composite scores, one row per scoring run, newest first
        (``computed_at``). The first row is the current grade. Empty when
        the location has no results.

    Raises
    ------
    SIScorecardError
        If *location_id* is empty or *offset* is negative.

    Examples
    --------
    >>> cli = si.client()
    >>> scores = si.get_scorecard(cli, location_id="000000000000018")  # Ithaca
    """
    if location_id is None or not str(location_id).strip():
        raise SIScorecardError("`location_id` must be a non-empty string.")

    limit = _clamp_limit(limit, max_limit=100)
    offset = int(offset)
    if offset < 0:
        raise SIScorecardError("`offset` must be a non-negative integer.")

    # No Accept: application/geo+json here: the server answers 400 (no geometry).
    data = perform(
        client,
        "/rest/v1/rpc/fn_scorecard_result_by_location_id",
        json={
            "p_location_id": str(location_id).strip(),
            "p_limit": limit,
            "p_offset": offset,
        },
        auth=False,
        retry=True,
    )
    return _as_dataframe(data)
