---
name: si-find-place
description: Use to find a place by name, OpenStreetMap id, location id or area id and get its boundary as a table.
---

# si-find-place: a place and its boundary

**Use it when** the user names a place, or has an OpenStreetMap (OSM) id, a location id or an area id, and
needs the boundary or the ids that later calls take.
**Not for** scoring a new area ([`si-score-area`](../si-score-area/SKILL.md)).

## The web block

- Look a place up by eye first: [the map](https://socialinfrastructure.info/#/map).
- Package docs: [packages page](https://socialinfrastructure.info/#/packages).
- Report a problem: [package issues](https://github.com/timothyfraser/socialinfrascorepy/issues).

## Steps

Every call needs the signed-in client from [`si-get-started`](../si-get-started/SKILL.md) (`authed` below): `authed = si.sign_in(si.client(), email, password)["client"]`.

1. **Search by name.** Returns candidate rows to choose from. Read `help(si.search_locations)`.

```python
import socialinfrascorepy as si

candidates = si.search_locations(authed, query="Ithaca", state="NY")
print(candidates)
```

2. **Resolve a name to one boundary.** Read `help(si.get_boundary_by_place_name)`.

```python
boundary = si.get_boundary_by_place_name(authed, query="Ithaca", state="NY")
```

3. **Use an OSM id.** Read `help(si.get_boundary_by_osm_id)`.

```python
boundary = si.get_boundary_by_osm_id(authed, osm_id=5128581)
```

4. **Use a location id.** Read `help(si.get_boundary_by_location_id)`. The id is a string.

```python
boundary = si.get_boundary_by_location_id(authed, location_id="42")
```

5. **Use an area id** from an earlier request. Read `help(si.get_boundary_by_area_id)`.

```python
boundary = si.get_boundary_by_area_id(authed, area_id="an-area-id")
```

6. **Keep the ids.** `location_id` feeds `get_scorecard()` and `get_sites()` in
   [`si-get-results`](../si-get-results/SKILL.md). Print the columns to see what came back.

## Do not

- Guess an id. Search first, then choose a row.
- Pass a number where `location_id` expects a string.
- Assume the first search row is the right place when several come back; show them to the user.

Arguments and returns: [`docs/client-api.qmd`](../../../docs/client-api.qmd).
