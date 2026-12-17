---
name: si-get-started
description: Use to install socialinfrascorepy, make a client, read with no account, create an account, sign in, reset a password or delete the account.
---

# si-get-started: install, client, account

**Use it when** the user has not installed the package yet, needs a client, or wants to sign up, sign in,
reset a password or delete their account.
**Not for** finding places ([`si-find-place`](../si-find-place/SKILL.md)) or errors
([`si-troubleshoot`](../si-troubleshoot/SKILL.md)).

## The web block

- Map, no install: [the map](https://socialinfrastructure.info/#/map).
- Package docs: [packages page](https://socialinfrastructure.info/#/packages).
- Report a problem: [package issues](https://github.com/timothyfraser/socialinfrascorepy/issues).

## Steps

1. **Install** from the public repository. The install line is in [`README.md`](../../../README.md).

```bash
pip install git+https://github.com/timothyfraser/socialinfrascorepy
```

2. **Make one client.** No setup is needed: with no arguments it points at the public project. Read
   `help(si.client)` for the arguments. The variables `SI_SUPABASE_URL` and `SI_SUPABASE_ANON_KEY` only
   override the default; the order is argument, then variable, then default. `SIClient` is the type it
   returns. It holds the public address and key, so you can already read with it, with no account.

```python
import socialinfrascorepy as si

cli = si.client()
found = si.search_locations(cli, "Ithaca")
```

3. **Only for scoring requests and account calls: sign up once.** Accounts are free. Read `help(si.sign_up)`.
   It sends a confirmation email; confirm the link. Read the password from an environment variable, never type it.

```python
import os

result = si.sign_up(cli, os.environ["SI_EMAIL"], os.environ["SI_PASSWORD"])
```

4. **Sign in.** `sign_in()` signs the client you pass in (and also returns it as the `client` element of a
   dict). Use that same `cli` for every account call.

```python
auth = si.sign_in(cli, os.environ["SI_EMAIL"], os.environ["SI_PASSWORD"])
```

5. **Reset a password.** Works signed out when you give the email. Read `help(si.send_password_reset)`.

```python
si.send_password_reset(cli, os.environ["SI_EMAIL"])
```

6. **Delete the account.** Permanent: it cannot be undone. Ask the user to confirm first. Read
   `help(si.delete_account)`.

```python
si.delete_account(cli)
```

## Do not

- Put a password, key or token in code or in a file; read them from environment variables.
- Call `sign_up()` again for a user who already has an account; use `sign_in()`.
- Call `delete_account()` without the user's clear yes.
- Ask for an account just to read places, scorecards or sites.

Arguments and returns: [`docs/client-api.qmd`](../../../docs/client-api.qmd). Walk-through:
[`docs/get-started.qmd`](../../../docs/get-started.qmd).
