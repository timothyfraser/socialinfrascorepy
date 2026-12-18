# `socialinfrascorepy`
<h3><b>Map Social Infrastructure in Your Neighborhood</b></h3>

---

<!-- badges: start -->
<!-- badges: end -->

<img src="https://raw.githubusercontent.com/timothyfraser/socialinfrascorepy/main/docs/icon_py_trimmed.png" align="right" height="300" alt="socialinfrascorepy logo" class="si-home-logo" />

**`socialinfrascorepy`** lets you use the [Social Infrastructure Scorecard](https://socialinfrastructure.info/)
from Python.
View social infrastructure sites (parks, community spaces, places of worship, and more),
request scorecards for new areas, and download results for analysis. Reading needs no account.

> Looking for R? See the companion package,
> **[`socialinfrascorer`](https://socialinfrastructure.info/#/packages/r)**.

Documentation: <https://socialinfrastructure.info/#/packages/py>.

----

## Installation

From PyPI:

```bash
pip install socialinfrascorepy
```

The development version, from GitHub:

```bash
pip install git+https://github.com/timothyfraser/socialinfrascorepy
```

## Quick start

```python
import socialinfrascorepy as si

# 1. Create a client (no setup, no account)
cli = si.client()

# 2. Read: find a place, then its boundary, scorecard and sites
found = si.search_locations(cli, "Ithaca")
poly = si.get_boundary_by_location_id(cli, "000000000000018")
scores = si.get_scorecard(cli, location_id="000000000000018")
sites = si.get_sites(cli, location_id="000000000000018")

# 3. For scoring requests, sign in (accounts are free; sign_up() once first)
si.sign_in(cli, "you@example.com", "your-password")
result = si.submit_request(cli, geometry=poly["geometry"].iloc[0], name="my-area")
```

See the [Getting Started](https://socialinfrastructure.info/#/packages/py)
guide for a detailed walkthrough.

## Example query and output

```python
boundary = si.get_boundary_by_place_name(
    cli,
    query="Ithaca",
    state="NY",
)
```

`boundary` is a one-row DataFrame with `location_id`, `area_type`, `area_id`,
`bounds_id`, `name`, `display_name` and `geometry` (a GeoJSON string).

## Key capabilities

| Area | Functions |
|------|-----------|
| **Reads (no account)** | `search_locations()`, `get_boundary_by_location_id()`, `get_boundary_by_area_id()`, `get_boundary_by_place_name()`, `get_scorecard()`, `get_sites()` |
| **Auth** | `sign_up()`, `sign_in()`, `send_password_reset()`, `delete_account()` (cannot be undone) |
| **Requests** | `submit_request()`, `get_request_status()`, `get_requests()` |
| **Fair use** | `get_usage()`, `get_remaining_queries()` |

Errors raise `SIScorecardError` with the server's message, `.status` and
`.retry_at`; over a fair-use limit the message says when to try again.

---

## Environment variables (optional)

No setup is needed: `client()` points at the public scorecard project by
default. These variables only override it. Precedence: the argument, then
`SI_SUPABASE_URL` / `SI_SUPABASE_ANON_KEY`, then `SUPABASE_URL` +
`SUPABASE_ANON_KEY` (only when both are set), then the default.

| Variable | Required | Purpose |
|----------|----------|---------|
| `SI_SUPABASE_URL` | No | Override the Supabase project URL |
| `SI_SUPABASE_ANON_KEY` | No | Override the Supabase publishable key |
| `SI_API_URL` | No | Override the open REST API address that `get_sites()` reads |
| `SUPABASE_URL` | No | 0.2.x name; read only together with `SUPABASE_ANON_KEY` |
| `SUPABASE_ANON_KEY` | No | 0.2.x name; read only together with `SUPABASE_URL` |

## Citation

To cite the software or the paper, see [`CITATION.cff`](CITATION.cff).

## For AI agents

Agents: read [`CLAUDE.md`](CLAUDE.md) first. The skills are in `.claude/skills/`; start with `socialinfrascorepy`.

---

## Methodology

The querying strategy behind Mapping Social Infrastructure is based on
the methodology described in:

> Fraser, T., Cherdchaiyapong, N., Tekle, W., Thomas, E., Zayas, J., Page-Tan, C., & Aldrich, D. P. (2022). Trust but verify: Validating new measures for mapping social infrastructure in cities. *Urban Climate*, 46, 101287.
> <https://doi.org/10.1016/j.uclim.2022.101287>

The scorecard design strategy is based on the methods described in:

> Fraser, T., Chen, S., Yin, C., Zhang, X., & Aldrich, D. P. (2025). Urban Anchors, Climate Shocks: Measuring Social Infrastructure and their Exposure to Natural Hazards in U.S. Cities. Cornell Systems Studio.
> DOI forthcoming.

The scorecard measures three dimensions of social infrastructure in a
neighborhood: **density** (how many facilities exist), **diversity** (the
variety of facility types), and **dispersion** (how evenly facilities are
spread across the area). These are combined into a composite letter-grade
score.

---

## Credits

**`socialinfrascorepy`** is developed by
**Tim Fraser** and **Nabira Ahmad**.

> For questions, please contact package maintainer **Tim Fraser** at <tmf77@cornell.edu>.

---

## License

`socialinfrascorepy` is free software under the **GNU General Public License
v3.0 only** (GPL-3.0-only). See [`LICENSE`](LICENSE).
