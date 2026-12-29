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
| `METRICS_PORT` | where the monitor reads the figures, without a token: never publish it; optional |
| `MIGRATION_DATABASE_URL` | the database, as its owner; for migrations only |

## Staging

Staging is one Linux machine with Docker. On each push to `main`, CI checks
the code, builds the image once, lists what is in it, rehearses a deployment
and a rollback on its own machine, signs a record of the build, then sends
that same image over SSH to staging. The machine refuses an image whose record
is missing, altered, or signed by a key it does not know.

It stays off until a person sets it up:

1. Choose an x86-64 machine that GitHub's CI machines can reach over SSH, on
   port 22 of a public address. Install Docker with Compose and Python 3.10 or
   later. The user that deploys can run `docker`, which equals root on the
   machine, so use one that holds nothing else.
2. On that machine, create the user and a key pair for this purpose only:

   ```
   sudo useradd --create-home --shell /bin/bash --groups docker deploy
   sudo -u deploy ssh-keygen -t ed25519 -N '' -f /home/deploy/staging
   sudo -u deploy sh -c 'mkdir -p -m 700 ~deploy/.ssh && cat ~deploy/staging.pub >> ~deploy/.ssh/authorized_keys && chmod 600 ~deploy/.ssh/authorized_keys'
   ```

3. In the repository's settings, under Secrets and variables, Actions, save the
   content of `/home/deploy/staging` as the secret `STAGING_SSH_KEY`, then
   delete that file from the machine. Where your GitHub plan offers
   environments for this repository, put the secret in an environment named
   `staging`, limited to the branch `main`, instead.
4. Add the variables `STAGING_USER` (`deploy`), `STAGING_KNOWN_HOSTS` and
   `STAGING_HOST` (the address). For the second, run this on the machine:
   `echo "<address> $(cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)"`.
   Add `STAGING_HOST` last: it turns deployment on.
5. Make the key that signs the builds, on your own machine:

   ```
   ssh-keygen -t ed25519 -N '' -C build -f build_signing
   ```

   In the repository's settings, create an environment named `build`, limited
   to the branch `main`, and save the content of `build_signing` in it as the
   secret `BUILD_SIGNING_KEY`. Then tell the machine whose builds it accepts, by
   hand and never from CI. On the machine, with the content of
   `build_signing.pub` in place of `<public key>`:

   ```
   sudo -u deploy mkdir -p /home/deploy/starter-app-staging
   echo 'build namespaces="build-record" <public key>' | sudo -u deploy tee /home/deploy/starter-app-staging/builders
   ```

   Delete `build_signing` from your own machine.
6. Push to `main`, or run the last CI run of `main` again.

Passwords and the API token are created on the machine at the first
deployment, in `starter-app-staging/.env`, and never leave it.

The application listens on the machine itself only, on port 8000. To reach it
from elsewhere, use `ssh -L 8000:127.0.0.1:8000`, or put a reverse proxy with
TLS in front.

## How a version goes into service

The new version starts beside the one in service and gets no caller until it
is healthy. Then it takes over, and no request is lost. If it does not become
healthy, the old one never stopped.

To let a few callers try it first, add two variables: `STAGING_SHARE`, for
example `10` callers in 100, and `STAGING_WATCH_MINUTES`, for example `15`.
The new version is taken back when it stops answering, when it breaks one of
its own two rules in `deploy/alerts.yml` (`NextTooManyErrors`, `NextTooSlow`),
or when fewer than 50 requests reached it, which is too few to tell. A browser
stays on the version it was given. A caller that keeps no cookies is drawn
again at each request, so it can meet both versions. Leave the share at zero
where there is little traffic, as on most staging machines.

Both versions use the same database meanwhile, so each migration must keep the
previous version working: add first, remove in a later release.

For each version, `records/` on the machine holds the signed record and the
list of components (CycloneDX), for a vulnerability scanner or an auditor.

## Alerts

A monitor (Prometheus) runs beside the application and compares it with the
service targets of the spec, one rule each in `deploy/alerts.yml`:

| Alert | Raised when |
|---|---|
| `ServiceDown` | the application or its database has not answered for a minute |
| `TooManyErrors` | more than 1 request in 100 failed over 10 minutes |
| `TooSlow` | 5 requests in 100 took over half a second, over 10 minutes |

When you change a rule, change its test in `deploy/alerts.test.yml`, which
`check` runs. On the machine, `python3 starter-app-staging/release.py alerts`
prints what is raised, and `ssh -L 9090:127.0.0.1:9090` opens the monitor.

Twice an hour the workflow **Alerts** asks staging, and opens a GitHub issue
for each alert, or `NoAnswer` when the machine cannot be reached. While the
issue is open the same alert opens no other. Run `/triage` with the issue, and
close it when it is dealt with. In a private repository each run uses a minute
of your plan: about 1,440 a month. GitHub may start a scheduled run late; for a
production people depend on, have the monitor call someone as well
(Prometheus Alertmanager).

## Requests: from an issue to a draft change

Put the label `triage` on an issue you want taken up, then run `/triage`. It
writes a draft in `docs/changes/` that you approve or not, or proposes a fix,
or says why nothing is needed. `python3 tools/tickets.py` lists the queue, the
alerts included; `python3 tools/tickets.py <number>` prints one issue. An issue
without the label is never taken: anyone can open one.

## Light approval

You approve every merge. Once this project has 50 reviewed plans behind it, you
may let the pipeline merge the smallest changes, and read them afterwards.
Sign-in, money, migrations, deployment, the checks, agent files and every
document you approve always wait for you. To turn it on:

1. `python3 .lintel/tools/approval.py --evidence` says whether there is enough.
2. Copy `.lintel/templates/docs/light-approval.md` to `docs/`, fill it in, set
   `Status: on`, and merge that yourself.
3. In the repository's settings, set the variable `LIGHT_APPROVAL` to `on`.

The workflow **Light approval** then merges what `approval.py` accepts, within
the limit you wrote, or prints why it did not. Set the variable to anything
else to stop at once. If a rule on `main` asks for a review by a person, that
rule wins and nothing is merged this way.

## Roll back

Run the workflow **Staging** by hand with the action `rollback`, or on the
machine: `python3 starter-app-staging/release.py rollback`. It starts the
previous version, with no interruption, and leaves the database as it is.

Nothing here backs the database up; add that before it holds data that matters.
