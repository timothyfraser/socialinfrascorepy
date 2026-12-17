---
name: si-get-started
description: Use to install socialinfrascorepy, make a client, create an account, sign in, reset a password or delete the account.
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
   `help(si.client)` for the arguments. The variables `SUPABASE_URL` and `SUPABASE_ANON_KEY` only override
   the default; the order is argument, then variable, then default. `SIClient` is the type it returns.

```python
import socialinfrascorepy as si

cli = si.client()
```

3. **Sign up once.** Read `help(si.sign_up)`. Read the password from an environment variable, never type it.

```python
import os

result = si.sign_up(cli, os.environ["SI_EMAIL"], os.environ["SI_PASSWORD"])
```

4. **Sign in.** `sign_in()` returns a dict; its `client` element is the signed-in client. Use that one for every
   account call.

```python
auth = si.sign_in(cli, os.environ["SI_EMAIL"], os.environ["SI_PASSWORD"])
authed = auth["client"]
```

5. **Reset a password.** Needs a signed-in client; it sends a reset email. Read `help(si.send_password_reset)`.

```python
si.send_password_reset(authed)
```

6. **Delete the account.** Permanent. Ask the user to confirm first. Read `help(si.delete_account)`.

```python
si.delete_account(authed)
```

## Do not

- Put a password, key or token in code or in a file; read them from environment variables.
- Call `sign_up()` again for a user who already has an account; use `sign_in()`.
- Call `delete_account()` without the user's clear yes.
- Send the user to a monorepo install path; the install line above is the only one.

Arguments and returns: [`docs/client-api.qmd`](../../../docs/client-api.qmd). Walk-through:
[`docs/get-started.qmd`](../../../docs/get-started.qmd).
