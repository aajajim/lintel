# Starting inside a company

For an application on your company's own platforms: Bitbucket Data Center,
Jenkins, OpenShift. You write code with your editor and its assistant, try each
version on your laptop with Podman, and only then does a platform see it.

```
python scripts/start.py ../orders --company ../our-defaults
```

It copies the starter `angular-fastapi-openshift` when the answers are Angular,
Python, PostgreSQL, Bitbucket Data Center, Jenkins and OpenShift. To take it
without the questions:

```
python scripts/new_project.py ../orders --starter angular-fastapi-openshift
```

## What you get

A small application that works: a sign-in, one list, one form, a service, a
database, its tests, and its way to production. `/skeleton` replaces its one
entity by yours.

| Where | Runs | How a version gets there |
|---|---|---|
| your editor | the code as you save it, without a container | `tools/run.py` |
| DEV, on the laptop | the finished application, from your files | `tools/deploy.py up dev` |
| UAT, on the laptop | the version you accept, with the book from `/try` | `up uat`: the image of DEV |
| Pre-production, on the laptop | the same, with production's limits | `rehearse`: forward, back, forward |
| Test project, on OpenShift | what Jenkins built from `main` | the pipeline |
| Production | the package Jenkins wrote | your company's deployment tool, or `up production` |

Each environment has its own database and access code. A version that does not
answer is taken back by itself.

## What waits until you are inside

Nothing about a company is needed to begin. These are values to fill in, none
changes the design:

| Detail | Goes in |
|---|---|
| Package mirror, certificate, base images, registry, scans | `deploy/company.json` |
| OpenShift projects, addresses, sizes | `deploy/environments.json` |
| Mandatory Jenkins library, name of the machine | the first lines of `Jenkinsfile` |
| What the deployment tool expects | it receives ordinary OpenShift files, in order |

Keep the filled files in the company's own folder, under `files/`: the next
project starts with them ([Setting up a project](setting-up.md)).

The project's own `docs/company.md` leads through Bitbucket, a first OpenShift
project, Jenkins and production, step by step, with whom to ask for what.

## Before real users

The starter has one access code for everyone. Install `auth/oidc` with
`/reprofile` to use the company's sign-in, have the database backed up, and
connect the platform's monitoring to the figures the application gives.

[Limits](limits.md) says what was not tried.
