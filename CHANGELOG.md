# Changelog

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
