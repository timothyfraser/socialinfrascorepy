---
name: si-find-place
description: Use to find a place by name, location id or area id and get its boundary as a table. No account needed.
---

# si-find-place: a place and its boundary

**Use it when** the user names a place, or has a location id or an area id, and needs the boundary or the ids
that later calls take.
**Not for** scoring a new area ([`si-score-area`](../si-score-area/SKILL.md)).

## The web block

- Look a place up by eye first: [the map](https://socialinfrastructure.info/#/map).
- Package docs: [packages page](https://socialinfrastructure.info/#/packages).
- Report a problem: [package issues](https://github.com/timothyfraser/socialinfrascorepy/issues).

## Steps

These are reads: no account and no sign-in. Make a client first: `cli = si.client()` (see
[`si-get-started`](../si-get-started/SKILL.md)).

1. **Search by name.** Returns candidate rows to choose from, best match first. Read `help(si.search_locations)`.

```python
import socialinfrascorepy as si

cli = si.client()
candidates = si.search_locations(cli, query="Ithaca", state="NY")
print(candidates)
```

2. **Resolve a name to one boundary.** Read `help(si.get_boundary_by_place_name)`.

```python
boundary = si.get_boundary_by_place_name(cli, query="Ithaca", state="NY")
```

3. **Use a location id.** Read `help(si.get_boundary_by_location_id)`. The id is a string; Ithaca is
   `"000000000000018"`.

```python
boundary = si.get_boundary_by_location_id(cli, location_id="000000000000018")
```

4. **Use an area id** from an earlier request. Read `help(si.get_boundary_by_area_id)`.

```python
boundary = si.get_boundary_by_area_id(cli, area_id="an-area-id")
```

5. **Keep the ids.** `location_id` feeds `get_scorecard()` and `get_sites()` in
   [`si-get-results`](../si-get-results/SKILL.md). The `geometry` column is a GeoJSON string that
   `submit_request()` accepts. Print the columns to see what came back.

## Do not

- Guess an id. Search first, then choose a row.
- Pass a number where `location_id` expects a string.
- Assume the first search row is the right place when several come back; show them to the user.

Arguments and returns: [`docs/client-api.qmd`](../../../docs/client-api.qmd).
