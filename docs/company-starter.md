# Starting inside a company

For an application on your company's own platforms: Bitbucket Data Center,
Jenkins, OpenShift. You write code with your editor and its assistant, try each
version on your laptop with Podman, and only then does a platform see it.

```
python scripts/start.py ../orders --company ../our-defaults
```

It copies the starter `angular-fastapi-openshift` when the answers are Angular,
Python, PostgreSQL, Bitbucket Data Center, Jenkins and OpenShift. To take it
without the questions, here with file storage:

```
python scripts/new_project.py ../orders --starter angular-fastapi-openshift --with storage/s3
```

## What you get

A small application that works: a sign-in, one list, one form, a service, a
database, its tests, and its way to production. `/skeleton` replaces its one
entity by yours.

Choose `storage/s3` among the services to keep files too. You then also get:

- a screen to add a file, list the files and download one;
- the service behind it, which limits the size, reads the type from the content,
  and compares a checksum before it gives a file back;
- a small open source S3 server beside the database of each laptop environment
  and in the tests, so nothing outside is needed to begin;
- on OpenShift, your company's own S3 storage, by settings only: address,
  bucket, keys, and the company's certificate.

| Where | Runs | How a version gets there |
|---|---|---|
| your editor | the code as you save it, without a container | `tools/run.py` |
| DEV, on the laptop | the finished application, from your files | `tools/deploy.py up dev` |
| UAT, on the laptop | the version you accept, with the book from `/try` | `up uat`: the image of DEV |
| Pre-production, on the laptop | the same, with production's limits | `rehearse`: forward, back, forward |
| Test project, on OpenShift | what Jenkins built from `main` | the pipeline |
| Production | the package Jenkins wrote | your company's deployment tool, or `up production` |

Each environment has its own database, files and access code. A version that does not
answer is taken back by itself.

## What waits until you are inside

Nothing about a company is needed to begin. These are values to fill in, none
changes the design:

| Detail | Goes in |
|---|---|
| Package mirror, certificate, base images, registry, scans | `deploy/company.json` |
| Address, bucket and keys of the S3 storage | asked by `tools/deploy.py secrets`, kept in the OpenShift project |
| OpenShift projects, addresses, sizes | `deploy/environments.json` |
| Mandatory Jenkins library, name of the machine | the first lines of `Jenkinsfile` |
| What the deployment tool expects | it receives ordinary OpenShift files, in order |

Keep the filled files in the company's own folder, under `files/`: the next
project starts with them ([Setting up a project](setting-up.md)).

The project's own `docs/company.md` leads through Bitbucket, a first OpenShift
project, Jenkins and production, step by step, with whom to ask for what.

## Services with working code

PostgreSQL and S3 storage work from the first day. Another service has a
profile, which gives the agents its rules, and `/skeleton` writes its code;
`database/oracle` is one. Working code for Oracle and for a read-only Hive
source may come later, if projects need it.

To add S3 to a project that has code already, install the profile with
`/reprofile`: it plans the work, and the starter's files are the example.

## Before real users

The starter has one access code for everyone. Install `auth/oidc` with
`/reprofile` to use the company's sign-in, have the database and the files backed up, and
connect the platform's monitoring to the figures the application gives.

[Limits](limits.md) says what was not tried.
