# Setting up a project

One command takes a project from nothing to ready for its first interview:

```
python scripts/start.py ../orders
```

1. It asks what the project needs: front end and design system, back end,
   database, services, code host, CI, hosting, how strict the checks are, how
   changes reach production, containers, package mirror, coding tool and models.
   Press Enter for the usual answer.
2. It writes the answers in `docs/setup.md`.
3. It installs the profiles they ask for. In a new folder, if a starter suits
   the answers, it copies that first; otherwise `/skeleton` builds the empty
   application later.
4. It says what your machine lacks, and the next step.

`--yes` takes the usual answer to every question.

To change an answer, edit `docs/setup.md` and run the command again: it asks
nothing and applies the file. Once code exists, use `/reprofile` instead,
which also plans the work the change causes.

Some answers are only recorded, for you and for the agents: the design system,
which `/screens` draws with, other systems, code host, CI, hosting and images.
`/spec` and `/skeleton` read the rest. Lintel has a ready-made pipeline for
two sets of answers: a Python service on PostgreSQL with GitHub and one Linux
machine, and [the same behind Angular screens with Bitbucket, Jenkins and
OpenShift](company-starter.md), which can keep files in S3 storage too. For anything else `/skeleton` writes it.

## A company's answers, once

Most answers are the same for every project of a company. Keep them in a
folder, in a private repository of its own:

```
our-defaults/
  setup.md        the same table, with only the rows the company decides
  profiles/       optional: the company's own profiles
  files/          optional: files copied into each new project, such as a
                  filled-in deploy/company.json
```

```
| Choice | Answer |
|---|---|
| Code host | Bitbucket Data Center |
| CI | Jenkins |
| Package mirror | https://packages.example.com/npm |
```

```
python scripts/start.py ../orders --company ../our-defaults
```

Only the rest is asked. The names of the choices are those in any
`docs/setup.md`. [Creating a profile](creating-a-profile.md) explains the
second folder. The third is copied once, when the project is created, over what
a starter brings. None may hold a password or a key.

## What the machine lacks

```
python .lintel/tools/ready.py
```

Run it in the project, on each machine that works on it. It looks at Python,
git, the commands your profiles need, the coding tool, the container command,
the package mirror and the repository, and says what to do about each thing
missing. It installs and changes nothing. A line marked `look` is something it
cannot see for you, such as your rights on the hosting platform.

In an editor that reads `.vscode/tasks.json`, this check, the
screens and the project's status are in the `Run Task` menu. The file is written for projects that use
Kilo Code, and is yours.

## Which model does what

Two answers set the model of the agents a session starts: those that build, and
those that review. Write the name as your coding tool shows it. Without an
answer they use the model of the session, so a session on the most expensive
model builds with it too.

Planning happens in the session you open. Choose your strongest model there for
`/frame`, `/domain`, `/spec` and `/plan`.
