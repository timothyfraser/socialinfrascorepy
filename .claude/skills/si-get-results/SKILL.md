---
name: si-get-results
description: Use to read a finished scorecard (grade A to E, density, diversity, dispersion) and its sites counted by type.
---

# si-get-results: read the scorecard and the sites

**Use it when** a place is already scored and the user wants its grade, its three dimensions, or its sites.
**Not for** scoring a new area ([`si-score-area`](../si-score-area/SKILL.md)) or reading public data with no
account ([`si-rest-api`](../si-rest-api/SKILL.md)).

## The web block

- See the grade on the map: [the map](https://socialinfrastructure.info/#/map).
- Package docs: [packages page](https://socialinfrastructure.info/#/packages).
- Cite the paper: [the paper](https://doi.org/10.1016/j.procs.2026.08.196).

## Steps

Every call needs the signed-in client from [`si-get-started`](../si-get-started/SKILL.md) (`authed` below): `authed = si.sign_in(si.client(), email, password)["client"]`.

1. **Get the scorecard** by `osm_id` or by `location_id`. Read `help(si.get_scorecard)` for the arguments.
   It returns one row per computed scorecard, newest first.

```python
import socialinfrascorepy as si

scores = si.get_scorecard(authed, osm_id=5128581)
print(scores.columns.tolist())
print(scores.head(1))
```

2. **Read the grade and the dimensions from the columns it prints.** The grade runs A to E. Density,
   diversity and dispersion are the three parts. Name only columns you saw in the output.

3. **Get the sites** for a location. Read `help(si.get_sites)`. The table has one row per site, including
   `name`, `type`, `source_id` and `source_confidence`. A call returns at most 1,000 rows, a random sample
   when the place has more.

```python
sites = si.get_sites(authed, location_id="42")
print(len(sites))
```

4. **Count the sites by type.**

```python
print(sites["type"].value_counts())
```

5. **Read `source_confidence` correctly.** It is Overture's 0 to 1 confidence that the place exists. The
   scorecard keeps Overture places above 0.90. Google Places sites have no value, so it is empty for them.

6. **Say when counts are a sample.** If `len(sites)` equals the limit, the counts are a sample, not the
   total. Say so.

## Do not

- Quote a grade you did not read from the returned table.
- Call a sample of sites the full count.
- Invent a column; print the column names first, as in step 1.

Arguments and returns: [`docs/client-api.qmd`](../../../docs/client-api.qmd).
