# Notes for any AI agent

This file is for agents that read `AGENTS.md` (Codex, Cursor, Copilot and others).

1. Read [`CLAUDE.md`](CLAUDE.md) first. It is written for every agent, not only Claude.
2. The skills are in [`.claude/skills/`](.claude/skills/), one folder each with a `SKILL.md`.
3. Load one skill, [`socialinfrascorepy`](.claude/skills/socialinfrascorepy/SKILL.md), for every request. It is the router: it tells you which of the six `si-*` skills to open.
4. The same rules apply to any agent: never invent a function, argument, route or limit; read fair-use limits from `get_remaining_queries()` or the live `GET /meta`.
5. Every fact has one home; [`CLAUDE.md`](CLAUDE.md#where-each-fact-lives) lists them. Link, do not copy.
