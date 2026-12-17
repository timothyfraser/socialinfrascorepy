"""Names people type that the database stores differently (internal).

Some official places are stored under a short or older name (Los Angeles is
stored as "La"), so searching the stored name finds the wrong places (Las
Vegas, Atlanta, ...) or nothing at all.  This table maps what people type to
the place's ``location_id``, so the place is found **by id**, never by
searching the stored name.  Keep it in step with the R package
(``R/place_aliases.R``).
"""

from __future__ import annotations

from typing import Dict, Optional

#: lower-case search text -> official place.
PLACE_ALIASES: Dict[str, Dict[str, str]] = {
    "los angeles": {
        "location_id": "000000000000020",
        "place_name": "Los Angeles",
        "country": "US",
        "state": "CA",
    },
    "new york": {
        "location_id": "000000000000027",
        "place_name": "New York",
        "country": "US",
        "state": "NY",
    },
    "new york city": {
        "location_id": "000000000000027",
        "place_name": "New York",
        "country": "US",
        "state": "NY",
    },
    "oklahoma city": {
        "location_id": "000000000000029",
        "place_name": "Oklahoma City",
        "country": "US",
        "state": "OK",
    },
    "berkeley": {
        "location_id": "000000000000003",
        "place_name": "Berkeley",
        "country": "US",
        "state": "CA",
    },
}


def _alias_for(text: object) -> Optional[Dict[str, str]]:
    """Return the alias row for *text* (stripped, any case), or ``None``."""
    key = " ".join(str(text).strip().lower().split())
    return PLACE_ALIASES.get(key)
