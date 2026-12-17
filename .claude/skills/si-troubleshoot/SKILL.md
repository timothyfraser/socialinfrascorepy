---
name: si-troubleshoot
description: Use when a call returns 401 or 429, a request waits too long or a limit is hit, and to read the remaining fair use.
---

# si-troubleshoot: errors, waits and limits

**Use it when** a package call raises `SIScorecardError`, the server answers 401 or 429, or a request has run
for a long time.
**Not for** choosing what to call ([`socialinfrascorepy`](../socialinfrascorepy/SKILL.md)).

## The web block

- Limits live in the API's `/meta`: [API explorer](https://socialinfrastructure.info/api-docs/).
- Ask a person: [community page](https://socialinfrastructure.info/#/community).
- Report a bug: [package issues](https://github.com/timothyfraser/socialinfrascorepy/issues).

## Diagnose in this order

1. **Read the message.** The package raises `SIScorecardError` with a plain message. Quote it exactly.

```python
import socialinfrascorepy as si

try:
    sites = si.get_sites(authed, location_id="42")
except si.SIScorecardError as err:
    print(err)
```

2. **A message saying a user must be authenticated, or a 401.** The sign-in is missing, wrong or expired.
   Sign in again and use the client it returns; see [`si-get-started`](../si-get-started/SKILL.md).

3. **A 429.** A limit was hit. Wait the `Retry-After` seconds, then retry once. Do not loop.

4. **Read what is left.** `get_remaining_queries()` returns one row of fair-use limits and usage. Read
   `help(si.get_remaining_queries)` for the columns.

```python
left = si.get_remaining_queries(authed)
print(left.T)
```

5. **Read the account.** Usage in a date range, and the profile:

```python
usage = si.get_usage(authed, start_date="2026-12-01")
profile = si.get_subscription(authed)
```

6. **Read the limits themselves from the live `/meta`** (`request_limits`, including `fair_use`), never from
   memory. Call: [`si-rest-api`](../si-rest-api/SKILL.md). More room is granted on request; tell the user to ask
   on the community page.

7. **A request that waits too long.** Check no faster than once every 30 seconds with
   `get_request_status()` ([`si-score-area`](../si-score-area/SKILL.md)). If it stays unfinished well past a
   few minutes, report it with the request id on the issues page.

## Do not

- Retry a 429 in a tight loop.
- Quote a limit that you did not read from `/meta` in this answer.
- Mention a monthly allowance; there is none.
- Print a password, key or token while debugging.
