# Changelog

## Unreleased

- README, `CLAUDE.md` and the get-started skill install from PyPI
  (`pip install socialinfrascorepy`); the GitHub line stays for the development version.

## 0.3.0

First release on PyPI. Reading needs no account.

- Licence is now GPL-3.0-only (it was a custom source-available licence).
- Requires Python 3.10 or newer. The unused `geo` extra is gone.
- Reads need no account: places, boundaries, scorecards and sites work signed
  out (B2).
- Errors show the server's message, with `.status` and `.retry_at` (B1).
- Sites match the grade: `get_sites()` returns one row per real-world site,
  the same sites the grade counts, from the open REST API (columns `place_id`,
  `name`, `type`, `sources`, `longitude`, `latitude`); `client()` gains
  `api_url` and the `SI_API_URL` variable (B11, replaces B3).
- Usable shapes: boundaries are GeoJSON strings (B4).
- Place search finds Los Angeles, New York, Oklahoma City and Berkeley (B5).
- Sign-ins renew themselves before they expire (B6).
- 60-second time limit; reads retry twice on connection failures and 502, 503,
  504 (B7).
- `sign_up()` keeps the display name; `send_password_reset(client, email)`
  works signed out (B8).
- Removed: `get_boundary_by_osm_id()` and every `osm_id` argument;
  `get_themes()` and `get_theme_keywords()` (now internal);
  `get_subscription()`; the `theme_ids`, `n_keywords` and `sites_grid_sqkm`
  arguments of `submit_request()` (B9).
- Settings: `SI_SUPABASE_URL` / `SI_SUPABASE_ANON_KEY` override the built-in
  project; the 0.2.x names are used only when both are set (B10).

Details of each change:

- Errors (B1): `SIScorecardError` shows the server's message (`message`, then
  `msg`, `error_description`, `error`), never raw JSON. It carries `.status`
  (same as `.status_code`) and `.retry_at` (an aware UTC datetime, or `None`).
  A fair-use refusal now ends "Try again after <local time>."
- Signed out versus signed in (B2): reads work signed out with the publishable
  key and use your token once you sign in. Calls that need an account fail
  before any network call with one message: "This needs a signed-in account.
  Accounts are free: call sign_up() once, then sign_in(client(), email,
  password)."
- Sessions (B6): `SIClient` holds a mutable session. `sign_in()` signs in the
  client you pass (and returns that same object), and a token with under 60
  seconds left is renewed automatically, visible on your own client. A failed
  renewal tells you to call `sign_in()` again. `SIClient` is no longer a
  dataclass (still read-only: `access_token` and `refresh_token` are properties).
- Reliability (B7): reads retry twice (3 tries, 1 s apart) on a connection
  failure or a 502, 503 or 504 reply; never on a timeout, 429, or other
  statuses, and never for sign-in, sign-up, reset or renewal. 60 s time limit.
- Accounts (B8): `sign_up()` sends `data.display_name` (it sent the ignored
  `options.data` before), reads the session from the top level of the reply, and
  when the project wants email confirmation it returns normally with a message
  "Check your email to confirm your account, then call sign_in()."
  `send_password_reset(client, email=None)` works signed out when you pass
  `email`; with none it uses the signed-in user's address.
- Settings (B10): when either `SI_SUPABASE_URL` or `SI_SUPABASE_ANON_KEY` is set,
  the legacy `SUPABASE_URL` / `SUPABASE_ANON_KEY` pair is ignored completely
  (sources are never mixed).
- Settings: `client()` reads its address and key in this order: the
  argument; then `SI_SUPABASE_URL` / `SI_SUPABASE_ANON_KEY`; then the 0.2.x
  names `SUPABASE_URL` + `SUPABASE_ANON_KEY`, but only when **both** are set
  (people have those names set for other projects, and mixing one project's
  address with another's key fails confusingly); then the built-in public
  scorecard project and its publishable key. Existing positional calls keep
  working.
- All HTTP now goes through `socialinfrascorepy._http` (`perform()` for
  Supabase, `get_public()` for the open REST API), with a 60-second time limit. Errors carry the server's message and a
  `status_code`.
- The package runs in the browser under Pyodide: on import it calls
  `pyodide_http.patch_all()` when `pyodide-http` is installed
  (`micropip.install("pyodide-http")`). `pyodide-http` is not a dependency.
- B9, removed: `get_themes()` and `get_theme_keywords()` are internal only
  (`_get_themes()`, `_get_theme_keywords()`); no deprecated aliases are left.
- B9, removed: `get_boundary_by_osm_id()` and every `osm_id` argument
  (`get_scorecard(client, location_id, ...)` now takes only a `location_id`).
  Use `search_locations()` to find a `location_id`, then
  `get_boundary_by_location_id()`. The `osm_id` column of boundaries stays.
- B9, removed: `get_subscription()` (accounts are free; there are no tiers).
  `get_remaining_queries()` shows your limits and use.
- B9, removed: `submit_request()` no longer takes `theme_ids`, `n_keywords`
  or `sites_grid_sqkm` (and no `**kwargs`); none of them is sent.
- B11 (replaces B3): `get_sites(client, location_id, limit=None)` sends one
  GET to `<api_url>/locations/<location_id>/sites/geojson` on the open REST
  API, with no credentials, and returns one row per real-world site (a place
  that two providers list is one row) with the columns `place_id`, `name`,
  `type`, `sources`, `longitude`, `latitude`. `limit` keeps the first rows.
  The columns `id`, `location_id`, `source_id` and `source_confidence` are
  gone. A 400 or 404 raises `SIScorecardError` with the server's message.
- B4: boundary functions return `geometry` as a GeoJSON string instead of hex
  WKB. `submit_request(geometry=)` accepts that string. `get_scorecard()` does
  not ask for GeoJSON (the server refuses it).
- B5: `search_locations()` and `get_boundary_by_place_name()` find Los
  Angeles, New York (also "New York City"), Oklahoma City and Berkeley, which
  the database stores under other names, by id. Official places are listed
  before places users drew (ids starting `USR`).
- Compiled `.pyc` files are no longer tracked; `.gitignore` covers them.

## 0.2.1 (2026-12-17)

### Changed

- `client()` needs no setup: `supabase_url` and `anon_key` are optional. The
  argument wins, then the `SUPABASE_URL` / `SUPABASE_ANON_KEY` environment
  variable, then the public scorecard project and its publishable key.
- Install line is the public repo:
  `pip install git+https://github.com/timothyfraser/socialinfrascorepy`.
  Package URLs point there too.
- `get_sites()` documents its columns (`name`, `type`, `source_id`,
  `source_confidence`) and the 1,000-row cap.

### Added

- Agent files: `CLAUDE.md`, `AGENTS.md`, `.claude/links.csv`, seven skills in
  `.claude/skills/`, and `tests/test_agent_files.sh`.
- `CITATION.cff` (software and the Procedia Computer Science paper).

## 0.2.0 (2026-10-11)

### Changed

- `get_remaining_queries()` now reports the scorecard's rolling fair-use
  limits. It calls the `fn_fair_use_status` RPC (replacing
  `fn_get_user_remaining_queries`) and returns one row with `tier`,
  `display_name`, `per_day`, `day_requests`, `remaining_today`,
  `per_hour`, `hour_requests`, `remaining_this_hour`, `km2_per_day`,
  `day_km2`, `km2_per_hour`, `hour_km2`, `concurrent`, `running`,
  `waiting_limit`, `waiting`, `hour_resets_at` and `day_resets_at`.
  Free-tier limits are 200 requests per day, 30 per hour, 50,000 km² per
  day, 15,000 km² per hour, and 3 running at once. Unlimited values are
  returned as missing (`NaN` / `NaT`), and remaining counts never go
  below zero.
- Documentation describes fair-use limits instead of a monthly allowance.

### Removed

- There is no `change_subscription()`: the scorecard is free and has no
  paid tiers to switch between. A test now guards that it stays out of
  the public API.

## 0.1.0

- Initial release.
