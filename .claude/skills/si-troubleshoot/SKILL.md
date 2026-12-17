---
name: si-troubleshoot
description: Use when a call returns 401 or 429, a request waits too long or a fair-use limit is hit, and to read the remaining fair use.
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

1. **Read the message.** The package raises `SIScorecardError` with the server's message, a `.status` and a
   `.retry_at`. Quote the message exactly.

```python
import socialinfrascorepy as si

cli = si.client()
try:
    sites = si.get_sites(cli, location_id="000000000000018")
except si.SIScorecardError as err:
    print(err, err.status, err.retry_at)
```

2. **A message saying this needs a signed-in account, or a 401.** Reads need no account, but scoring requests
   and account calls do. Accounts are free. Sign in again with the same client; see
   [`si-get-started`](../si-get-started/SKILL.md).

3. **A 429, or a message about a fair-use limit.** The message says when to try again (`.retry_at`). Wait
   until then, then retry once. Do not loop.

4. **Read what is left.** `get_remaining_queries()` returns one row of fair-use limits and usage. Read
   `help(si.get_remaining_queries)` for the columns. Both calls need a signed-in client.

```python
left = si.get_remaining_queries(cli)
print(left.T)
```

5. **Read your usage** in a date range:

```python
usage = si.get_usage(cli, start_date="2026-12-01")
```

6. **Read the limits themselves from `get_remaining_queries()`** or the live `/meta` (`request_limits`),
   never from memory. Call: [`si-rest-api`](../si-rest-api/SKILL.md). More room is granted on request; tell
   the user to ask on the community page.

7. **A request that waits too long.** Check no faster than once every 30 seconds with
   `get_request_status()` ([`si-score-area`](../si-score-area/SKILL.md)). If it stays unfinished well past a
   few minutes, report it with the request id on the issues page.

## Do not

- Retry a 429 in a tight loop.
- Quote a limit that you did not read in this answer.
- Mention a monthly allowance; there is none.
- Print a password, key or token while debugging.
