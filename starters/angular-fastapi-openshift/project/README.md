# starter-app

Screens and a service around one trivial entity, created from a Lintel
starter. Replace this paragraph with what the application does and for whom.

How it is built: [docs/architecture.md](docs/architecture.md). How it reaches
OpenShift, step by step: [docs/company.md](docs/company.md).

## What you need

- Linux, macOS, or WSL2 on Windows. On Windows, keep the project inside WSL2
  and open it from your editor there.
- [uv](https://docs.astral.sh/uv/), which also installs the right Python
- Node.js 22.22 or later, or 24, with npm
- Podman
- Python 3.10 or later as `python3`, for the scripts in `tools/`

## Install, check, run

```
git config core.hooksPath .githooks
python3 tools/install.py
python3 tools/check.py
PORT=8000 python3 tools/run.py
```

`install` takes packages from your company's mirror when `deploy/company.json`
names one. `check` runs before each commit and needs no network once the
database image is on the machine; `--full` adds the audit of the dependencies,
and Jenkins runs it. `run` is for writing code: a throwaway database, the
service on the port you give, and the screens on the next one (8001 here),
which change as you save. It prints the access code, and writes the logs to
`var/log/app.log`.

After a change of the service's interface: run the tests once with
`UPDATE_SCHEMA=1`, then `npm run api` in `frontend/`.

## The environments on your machine

| Environment | Runs | Address | Use it to |
|---|---|---|---|
| `dev` | the files as they are now | http://127.0.0.1:8101 | see the finished application |
| `uat` | the version that `dev` runs | http://127.0.0.1:8102 | try it as a user would, and accept it |
| `preprod` | the version that `uat` runs, with production's limits | http://127.0.0.1:8103 | rehearse the release and the way back |

```
python3 tools/deploy.py up dev        # builds the image, then starts it
python3 tools/deploy.py try dev       # the tests of the screens, in a browser
git commit ...                        # uat takes committed versions only
python3 tools/deploy.py up dev
python3 tools/deploy.py up uat
python3 tools/deploy.py rehearse      # preprod: forward, back, forward again
python3 tools/deploy.py status
```

Each has its own database and access code, and keeps its data until
`python3 tools/deploy.py reset <environment>` deletes it. The image is built
once: the one you accepted is the one that goes on. They use the file that goes
to OpenShift, under a user number the image does not know, as OpenShift does.
What they cannot show: the platform's network rules, its route and
certificate, and two copies at once.

A version that does not answer is taken back by itself. To try the image that
Jenkins built instead of your own: `python3 tools/deploy.py up uat --image <its name>`.

`try` needs a browser: `npx playwright install chromium` in `frontend/`, or
`BROWSER_PATH` with the path of an installed Chrome or Chromium.

## Settings of the service

Read from the environment, in `backend/app/config.py` and nowhere else.

| Setting | Meaning |
|---|---|
| `DATABASE_URL` | the database, as the role `app`, which cannot change the schema |
| `API_TOKEN` | the access code, at least 32 characters |
| `LOG_DIR` | a folder that also receives the logs; optional |
| `METRICS_PORT` | where monitoring reads the figures, without a code: never open it; optional |
| `MIGRATION_DATABASE_URL` | the database, as its owner; for migrations only |

## Signing in

One access code, shared by everyone, until you connect the company's sign-in:
install the profile `auth/oidc` with `/reprofile`. Do that before real users or
real data. The code is never stored in the browser, so reloading the page asks
for it again.
