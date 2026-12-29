# starter-app

A web service with one trivial entity, created from a Lintel starter. Replace
this paragraph with what the application does and for whom.

How it is built: [docs/architecture.md](docs/architecture.md).

## What you need

- [uv](https://docs.astral.sh/uv/), which also installs the right Python
- Docker with Compose, for the database
- Python 3.10 or later as `python3`, for the scripts in `tools/`

## Install, check, run

```
git config core.hooksPath .githooks
uv sync --directory backend
python3 tools/check.py
PORT=8000 python3 tools/run.py
```

`check` runs before each commit and needs no network once the database image
is on the machine. `python3 tools/check.py --full` adds the dependency audit;
CI runs it. `run` uses a throwaway database, prints a ready-made request, and
writes its logs to `var/log/app.log`.

## Settings

Read from the environment, in `backend/app/config.py` and nowhere else.

| Setting | Meaning |
|---|---|
| `DATABASE_URL` | the database, as the role `app`, which cannot change the schema |
| `API_TOKEN` | what callers present; at least 32 characters |
| `LOG_DIR` | a folder that also receives the logs; optional |
| `MIGRATION_DATABASE_URL` | the database, as its owner; for migrations only |

## Staging

Staging is one Linux machine with Docker. On each push to `main`, CI checks
the code, builds the image once, rehearses a deployment and a rollback on its
own machine, then sends that same image over SSH to staging.

It stays off until a person sets it up:

1. On the machine: install Docker with Compose and Python 3.10 or later, and
   create a user for deployments that may run `docker`. That right equals root
   on the machine, so use a machine that holds nothing else.
2. Create a key pair for this purpose only. Add its public half to that user's
   `~/.ssh/authorized_keys`.
3. In the repository's settings, create the environment `staging`, limited to
   the branch `main`. Give it the secret `STAGING_SSH_KEY`, the private half.
4. Add the repository variables `STAGING_USER`, `STAGING_KNOWN_HOSTS` (the
   output of `ssh-keyscan <host>`, compared with the machine's own key) and
   `STAGING_HOST`. The last one turns deployment on.

Passwords and the API token are created on the machine at the first
deployment, in `starter-app-staging/.env`, and never leave it.

The application listens on the machine itself only, on port 8000. To reach it
from elsewhere, use `ssh -L 8000:127.0.0.1:8000`, or put a reverse proxy with
TLS in front.

## Roll back

Run the workflow **Staging** by hand with the action `rollback`, or on the
machine: `python3 starter-app-staging/release.py rollback`. It starts the
previous version and leaves the database as it is, so each migration must keep
the previous version working: add first, remove in a later release.

A deployment that does not become healthy is undone without anyone asking.
Nothing here backs the database up; add that before it holds data that matters.
