---
name: si-rest-api
description: Use to read public scores, cities and sites over HTTP with no package, no account and no key.
---

# si-rest-api: the open REST API

**Use it when** the user wants published grades, cities or sites in code and does not need to score a new
area. This is the no-package path; the package's `get_sites()` reads the same API.
**Not for** scoring a new area ([`si-score-area`](../si-score-area/SKILL.md)) or account calls.

## The web block

- API base address: [the API](https://socialinfrastructure.info/content/7194022a-1e64-433b-894c-f992d5ca5aca).
- Every route, with its arguments: [API explorer](https://socialinfrastructure.info/api-docs/).
- Map, to check an answer by eye: [the map](https://socialinfrastructure.info/#/map).

## The routes

All are `GET`, with no key. Use only these 28. For arguments and answers, open the explorer.

- **Service:** `/`, `/health`, `/meta`
- **Cities and sites:** `/sites/stats`, `/cities`, `/cities/{id_or_name}`, `/cities/{id_or_name}/meta`,
  `/cities/{id_or_name}/sites`, `/cities/{id_or_name}/sites/geojson`, `/cities/{id_or_name}/summary`
- **Grids:** `/cities/{id_or_name}/grid/geojson`, `/cities/{id_or_name}/grid/infra/geojson`
- **Locations:** `/locations`, `/locations/suggest`, `/locations/ranks`, `/locations/resolve/{id_or_name}`,
  `/locations/{location_id}/sites/geojson`
- **Scorecards:** `/scorecard`, `/scorecard/cities`, `/scorecard/rankings`, `/scorecard/compare`,
  `/scorecard/random`, `/scorecard/{id_or_name}`, `/scorecard/{id_or_name}/breakdown`, `/benchmarks`
- **Access:** `/access/summary`, `/access/{location_id}`, `/access/{location_id}/surface`

## Steps

1. **Set the base address** once. Use the address in the web block above, with no trailing slash.

```bash
API="https://socialinfrastructure.info/content/7194022a-1e64-433b-894c-f992d5ca5aca"
```

2. **A grade for a place:** `/scorecard/{id_or_name}`. `{id_or_name}` is a city id in lower case (`seattle`,
   `boston`, `nyc`, `la`); `Seattle` returns 404. List the ids with `/scorecard/cities`. Print the JSON and read
   the grade from it (`grade`, `final_score`); do not guess other field names. Each value comes as a one-item
   list (`"grade": ["B"]`), so in Python read `r["grade"][0]`.

```bash
curl -s "$API/scorecard/seattle"
```

3. **Site counts by type:** `/scorecard/{id_or_name}/breakdown`. One small answer: `scorecard` plus
   `counts_by_type`, a list of `type` and `count`. Use this for totals.

```bash
curl -s "$API/scorecard/seattle/breakdown"
```

4. **Every site in a city:** `/cities/{id_or_name}/sites` returns `sites` (each with `id`, `name`, `type`,
   `geometry`) and `count`. It has no row cap, so a large city runs to several megabytes. Pass `type` to
   narrow it: one of `Park`, `Place of Worship`, `Social Business`, `Community Space` (spelled exactly so,
   URL-encoded).

```bash
curl -s "$API/cities/seattle/sites?type=Place%20of%20Worship"
```

   For a `location_id` (not a city id) use `/locations/{location_id}/sites/geojson`: a GeoJSON
   FeatureCollection with one point per real-world site, the same sites the grade counts. Properties:
   `place_id`, `name`, `type`, `source`, `sources`. A bad id gives 400, an unknown one 404 (JSON `error`).

```bash
curl -s "$API/locations/000000000000018/sites/geojson"
```

5. **The limits:** `/meta`. Read `request_limits` here, live, whenever a limit matters. Never type a limit
   from memory.

```bash
curl -s "$API/meta"
```

6. **In Python**, with the `requests` library, which the package already depends on.

```python
import requests

API = "https://socialinfrastructure.info/content/7194022a-1e64-433b-894c-f992d5ca5aca"
grade = requests.get(f"{API}/scorecard/seattle", timeout=30).json()["grade"][0]
counts = requests.get(f"{API}/scorecard/seattle/breakdown", timeout=30).json()["counts_by_type"]
meta = requests.get(f"{API}/meta", timeout=30).json()
print(grade, counts, meta["request_limits"])
```

7. **On a 429,** wait the `Retry-After` seconds, then retry once. See
   [`si-troubleshoot`](../si-troubleshoot/SKILL.md).

## Do not

- Name a route that is not in the list above. Account, request and internal routes are not public.
- Send a key; none is needed.
- Type a rate limit; the live `/meta` is the only source.
