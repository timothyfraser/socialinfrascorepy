# socialinfrascorepy: notes for AI agents

Read this first. Then load one skill, the router: [`socialinfrascorepy`](.claude/skills/socialinfrascorepy/SKILL.md).
It reads the user's request and tells you which task skill to open. Every fact has one home, listed at the end;
link to it, do not copy it.

- [What the scorecard is](#what-the-scorecard-is)
- [Do you need the package?](#do-you-need-the-package)
- [The repository](#the-repository)
- [Tasks and the skill for each](#tasks-and-the-skill-for-each)
- [Rules](#rules)
- [Where each fact lives](#where-each-fact-lives)

## What the scorecard is

The Social Infrastructure Scorecard grades places from A to E. The grade comes from the density, diversity and
dispersion of four kinds of sites: parks, places of worship, social businesses and community spaces.

The scorecard is free and public. Accounts exist for attribution and fair use, not to pay.

`socialinfrascorepy` is the Python client. `get_sites()` reads the open REST API below (no account, no key);
everything else uses Supabase Auth and PostgREST.

## Do you need the package?

Usually not. Go down this list and stop at the first row that fits:

1. **Just look at a scored place.** Use the website map: [the map](https://socialinfrastructure.info/#/map).
   No install, no account.
2. **Read published scores, cities or sites in code.** Use the open REST API: no package, no key. Skill:
   [`si-rest-api`](.claude/skills/si-rest-api/SKILL.md). Every route is in the
   [API explorer](https://socialinfrastructure.info/api-docs/).
3. **Read places, scorecards and sites in Python, score a new area, or use account features.** Use this
   package. Reads need no account. Install it:

```bash
pip install git+https://github.com/timothyfraser/socialinfrascorepy
```

The same package exists for R: [`socialinfrascorer`](https://github.com/timothyfraser/socialinfrascorer).
Package docs for both: [packages page](https://socialinfrastructure.info/#/packages).

No setup is needed to make a client: `si.client()` points at the public project and the public API. The
environment variables `SI_SUPABASE_URL`, `SI_SUPABASE_ANON_KEY` and `SI_API_URL` only override them.

## The repository

| Path | What is there |
|---|---|
| [`README.md`](README.md) | Installation, quick start, how to cite |
| [`src/socialinfrascorepy/`](src/socialinfrascorepy/) | The package; `__init__.py` lists every export in `__all__` |
| [`docs/`](docs/) | Quarto guides: `get-started.qmd`, `client-api.qmd`, `workflows.qmd` |
| [`tests/`](tests/) | pytest tests, and `test_agent_files.sh` for these agent files |
| [`CITATION.cff`](CITATION.cff) | How to cite the software and the paper |
| [`.claude/skills/`](.claude/skills/) | The skills: one router and six task skills |
| [`.claude/links.csv`](.claude/links.csv) | Every web address the agent files use |

## Tasks and the skill for each

Python examples use `import socialinfrascorepy as si` and call `si.<name>(...)`.

| You want to | You call | Skill |
|---|---|---|
| Make a client, sign up, sign in, reset a password, delete the account | `client`, `sign_up`, `sign_in`, `send_password_reset`, `delete_account` (cannot be undone) | [`si-get-started`](.claude/skills/si-get-started/SKILL.md) |
| Find a place and its boundary | `search_locations`, `get_boundary_by_place_name`, `get_boundary_by_location_id`, `get_boundary_by_area_id` | [`si-find-place`](.claude/skills/si-find-place/SKILL.md) |
| Score a place or drawn area and wait | `submit_request`, `get_request_status`, `get_requests` | [`si-score-area`](.claude/skills/si-score-area/SKILL.md) |
| Read a finished scorecard and its sites | `get_scorecard`, `get_sites` | [`si-get-results`](.claude/skills/si-get-results/SKILL.md) |
| Read public data over HTTP, no package | none (HTTP only) | [`si-rest-api`](.claude/skills/si-rest-api/SKILL.md) |
| Fix a 401 or 429, or read remaining fair use | `get_remaining_queries`, `get_usage` | [`si-troubleshoot`](.claude/skills/si-troubleshoot/SKILL.md) |

## Rules

- **Never invent a function, argument, route or limit.** If it is not in `__all__`, the docstrings
  (`help(si.get_sites)`) or the API explorer, it does not exist.
- **Fair-use limits come from `get_remaining_queries()` and `get_usage()` (or the live `GET /meta`) at the
  time you answer.** Never type a limit from memory. There is no monthly allowance.
- **Reads need no account.** Account calls need one `client()`, then `sign_in()`; it signs that same client in.
- **`delete_account()` cannot be undone.** Ask the user before you call it.
- **Poll `get_request_status()` no faster than once every 30 seconds.**
- **On HTTP 429, wait the `Retry-After` seconds, then retry once.** A 401 means the sign-in is missing or wrong.
- **Never put a password, key or token in code or in a file.** Read them from environment variables.
- **Never link into a private repository.** Every web address you give a user must be in
  [`.claude/links.csv`](.claude/links.csv).
- **`get_sites()` returns one row per real-world site of a place**, the same sites the grade counts, as a
  DataFrame with the columns `place_id`, `name`, `type`, `sources`, `longitude` and `latitude`.

## Where each fact lives

| Fact | Its one home |
|---|---|
| A function's arguments and return | the docstring (`help(si.name)`), [`docs/client-api.qmd`](docs/client-api.qmd) |
| Install line | [`README.md`](README.md) Installation |
| A first full walk-through | [`docs/get-started.qmd`](docs/get-started.qmd) |
| Longer workflows | [`docs/workflows.qmd`](docs/workflows.qmd) |
| Fair-use limits | `get_remaining_queries()`, `get_usage()`, live `GET /meta` (`request_limits`) |
| Public REST routes | the [API explorer](https://socialinfrastructure.info/api-docs/) |
| Which skill does what | [`.claude/skills/socialinfrascorepy/SKILL.md`](.claude/skills/socialinfrascorepy/SKILL.md) |
| Web addresses | [`.claude/links.csv`](.claude/links.csv) |
| How to cite | [`CITATION.cff`](CITATION.cff) |
