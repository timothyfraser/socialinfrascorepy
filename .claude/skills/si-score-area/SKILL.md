---
name: si-score-area
description: Use to request a scorecard for a place or a drawn area, pick themes, and wait until the request finishes.
---

# si-score-area: ask for a score and wait

**Use it when** the place has no scorecard yet, or the user draws their own area and wants it scored.
**Not for** reading a finished scorecard ([`si-get-results`](../si-get-results/SKILL.md)) or a 401 or 429
([`si-troubleshoot`](../si-troubleshoot/SKILL.md)).

## The web block

- Check the map first; the place may already be scored: [the map](https://socialinfrastructure.info/#/map).
  Anyone can draw there, but "Score this area" needs a sign-in too.
- With too many requests already waiting, the next submit is refused with a message saying so; wait for some to
  finish.
- Package docs: [packages page](https://socialinfrastructure.info/#/packages).
- Where to ask: [community page](https://socialinfrastructure.info/#/community).

## Steps

Every call needs the signed-in client from [`si-get-started`](../si-get-started/SKILL.md) (`authed` below): `authed = si.sign_in(si.client(), email, password)["client"]`.

1. **Read the limits first, live.** Fetch `GET /meta` and read `request_limits` for the largest and smallest
   drawn area and the fair-use limits. Do not type a limit from memory. See
   [`si-rest-api`](../si-rest-api/SKILL.md) for the call.

2. **Pick themes.** Read `help(si.get_themes)`, then `help(si.get_theme_keywords)`.

```python
import socialinfrascorepy as si

themes = si.get_themes(authed)
print(themes)
keywords = si.get_theme_keywords(authed, theme_ids=[1, 3, 4])
```

3. **Submit the request** with a GeoJSON Polygon or MultiPolygon in longitude, latitude order (CRS 4326).
   Read `help(si.submit_request)` for every argument.

```python
geom = {
    "type": "Polygon",
    "coordinates": [[
        [-122.32, 47.60], [-122.30, 47.60],
        [-122.30, 47.62], [-122.32, 47.62],
        [-122.32, 47.60],
    ]],
}
result = si.submit_request(authed, geometry=geom, theme_ids=[1, 3, 4])
request_id = result["request"]["id"]
```

4. **Wait, politely.** Check no faster than once every 30 seconds. Processing takes a few minutes.

```python
import time

time.sleep(30)
status = si.get_request_status(authed, request_id)
print(status["status"].iloc[0])
```

5. **Repeat step 4 until it ends.** The status moves from `pending` to `processing`, then ends as `success`
   or `failed`. On `failed`, print the whole status row to the user and do not resubmit the same area unchanged.
   On `success`, read results with
   [`si-get-results`](../si-get-results/SKILL.md), using `result["location_id"]`.

6. **List past requests.** Read `help(si.get_requests)`.

```python
mine = si.get_requests(authed)
```

## Do not

- Poll faster than once every 30 seconds.
- Submit again while a request is still running.
- Send an area outside the limits in `GET /meta`; the server refuses it.
- On a 429, loop. Wait the `Retry-After` seconds, retry once, then see
  [`si-troubleshoot`](../si-troubleshoot/SKILL.md).

Walk-through: [`docs/get-started.qmd`](../../../docs/get-started.qmd). Workflows:
[`docs/workflows.qmd`](../../../docs/workflows.qmd).
