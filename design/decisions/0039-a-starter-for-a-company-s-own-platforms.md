# 0039: A starter for a company's own platforms

Date: 2026-12-29
Status: accepted

## Context

The first starter fits GitHub and one Linux machine. A person inside a company
has other platforms: Bitbucket, Jenkins, OpenShift, an internal package mirror,
imposed base images and scans, a deployment tool of the company. Many of these
details are known only once inside, and none may be in this repository. That
person develops in an editor and wants to try the finished application on a
laptop, in several environments, before a platform sees it.

## Decision

- A second starter, `angular-fastapi-openshift`. `start.py` proposes it when
  the answers fit.
- Whatever differs between companies is a value in two files of the project,
  `deploy/company.json` and `deploy/environments.json`, or a line of the
  `Jenkinsfile`. Empty values use public sources, so it works before any is
  known.
- A company's folder may hold `files/`, copied into each new project. That is
  where the filled-in settings are kept, privately.
- One description of the application runs with Podman on the laptop and on
  OpenShift. The laptop uses a user number the image does not know, as
  OpenShift does.
- `dev`, `uat` and `preprod` pass one image along; each has its own data.
- For a deployment tool imposed by the company, the pipeline writes ordinary
  files with every value filled in, and stops there.
- A starter may take files from another one. The Python service and its checks
  exist once.

## Alternatives considered

- Wait for the company's details: they change values, not the design.
- A profile for OpenShift and one for Jenkins: rules for agents, but nobody
  would have run them. They can follow from what projects learn.
- Development inside a container: the person's editor and its assistant run
  outside, and a container per tool is one more thing to keep working.
- Helm, Kustomize or a Compose file: see the starter's own decision record.

## Consequences

- CI creates a project, takes it through Podman, and deploys it to a real
  Kubernetes that enforces OpenShift's usual restrictions. OpenShift itself,
  its routes, Jenkins, Bitbucket and XL Deploy were not tried.
- A change to the shared service touches both starters; both have their CI.
- Everyone shares one access code until a project adds `auth/oidc`.
- PostgreSQL only. Oracle and a read-only Hive source may come later.
