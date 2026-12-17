---
name: si-get-results
description: Use to read a finished scorecard (grade A to E, density, diversity, dispersion) and its sites counted by type. No account needed.
---

# si-get-results: read the scorecard and the sites

**Use it when** a place is already scored and the user wants its grade, its three dimensions, or its sites.
**Not for** scoring a new area ([`si-score-area`](../si-score-area/SKILL.md)) or reading public data with no
package ([`si-rest-api`](../si-rest-api/SKILL.md)).

## The web block

- See the grade on the map: [the map](https://socialinfrastructure.info/#/map).
- Package docs: [packages page](https://socialinfrastructure.info/#/packages).
- Cite the paper: [the paper](https://doi.org/10.1016/j.procs.2026.08.196).

## Steps

These are reads: no account and no sign-in. Use `cli = si.client()` and a `location_id` from
[`si-find-place`](../si-find-place/SKILL.md).

1. **Get the scorecard** by `location_id`. Read `help(si.get_scorecard)` for the arguments.
   It returns one row per computed scorecard, newest first.

```python
import socialinfrascorepy as si

cli = si.client()
scores = si.get_scorecard(cli, location_id="000000000000018")
print(scores.columns.tolist())
print(scores.head(1))
```

2. **Read the grade and the dimensions from the columns it prints.** The grade runs A to E. Density,
   diversity and dispersion are the three parts. Name only columns you saw in the output.

3. **Get the sites** for a location. Read `help(si.get_sites)`. It returns one row per real-world site, the
   same sites the grade counts, with the columns `place_id`, `name`, `type`, `sources`, `longitude` and
   `latitude`. It reads the open REST API, so no account is needed.

```python
sites = si.get_sites(cli, location_id="000000000000018")
print(len(sites))
```

4. **Count the sites by type.**

```python
print(sites["type"].value_counts())
```

5. **Read `sources` correctly.** It names the data provider that listed the site (`google_places` or
   `overture`), or both joined by `+` (`google_places+overture`) when both list the same place. A place
   that both list is one row.

6. **Say when you cut it short.** If you passed `limit` to `get_sites()`, the counts are partial, not the
   total. Say so.

## Do not

- Quote a grade you did not read from the returned table.
- Call a `limit`-ed set of sites the full count.
- Invent a column; print the column names first, as in step 1.

Arguments and returns: [`docs/client-api.qmd`](../../../docs/client-api.qmd).
