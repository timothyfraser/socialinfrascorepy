---
name: socialinfrascorepy
description: Use for any request about social infrastructure scores, grades or sites from Python, to decide between the website, the open REST API or the package and hand off to the matching si-* skill.
---

# socialinfrascorepy: the router

**Use it when** the request is about the Social Infrastructure Scorecard: a grade for a place, the sites in a
city, scoring a new area, or an error from the package.
**Not for** editing the package source or the website.

## The web block

- Map, no install: [the map](https://socialinfrastructure.info/#/map).
- Package docs for R and Python: [packages page](https://socialinfrastructure.info/#/packages).
- Every public route: [API explorer](https://socialinfrastructure.info/api-docs/).

## Decide in this order

1. **Only want to look at a scored place?** Send them to the website map. Nothing to install.
2. **Want published scores, cities or sites in code, with no account?** Load
   [`si-rest-api`](../si-rest-api/SKILL.md). No package, no key.
3. **Want to read places, scorecards or sites in Python (no account), score a new area, or use account
   features?** Use this package. Pick the row below.
4. **Got an error, or a request waits too long?** Load [`si-troubleshoot`](../si-troubleshoot/SKILL.md).

## Route the request

| The user says something like | Load |
|---|---|
| "install", "make a client", "sign up", "sign in", "reset my password", "delete my account" | [`si-get-started`](../si-get-started/SKILL.md) |
| "find Ithaca", "boundary for this place", "which place is this" | [`si-find-place`](../si-find-place/SKILL.md) |
| "score this area", "draw a polygon", "is it done yet" | [`si-score-area`](../si-score-area/SKILL.md) |
| "the grade", "density, diversity, dispersion", "sites by type" | [`si-get-results`](../si-get-results/SKILL.md) |
| "no account", "just the data", "curl", "an API" | [`si-rest-api`](../si-rest-api/SKILL.md) |
| "401", "429", "too many requests", "how many requests do I have left" | [`si-troubleshoot`](../si-troubleshoot/SKILL.md) |

## Requests that need two skills

- **Score a new place from scratch:** `si-get-started`, then `si-find-place`, then `si-score-area`, then
  `si-get-results`.
- **A request that failed or stalled:** `si-troubleshoot`, then back to the skill it came from.

## Rules

Never invent a function, argument, route or limit. Fair-use limits come from `get_remaining_queries()` or the live `GET /meta`. The full list is in
[`CLAUDE.md`](../../../CLAUDE.md#rules).
