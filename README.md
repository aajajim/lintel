# Lintel

**The beam that carries your AI-built code.**

A lintel is the beam above an opening that carries the load of the wall. In
a building nobody notices it; without it the wall comes down. Lintel does
that job for software built with AI coding agents: a small kit you install
into a project so the agents work inside a harness, with written intent
going in, mechanical checks coming out, and everything worth remembering
stored in the repository.

The core is the same for every project. What differs between projects (the
technical stack, how strict the checks are, how work reaches production,
optional data patterns) comes from profiles you choose at installation. It
works with Claude Code and Kilo Code.

![The eight stages of the lifecycle, from Frame to Evolve, each with the artifact it produces, and the loop back to Spec for each new change](assets/lifecycle.svg)

Status: version 1.4.0, an early release tested on small projects only.

## Principles

1. **Verification is the constraint.** Agents generate faster than anyone
   can check. Lintel spends its effort on what proves a change, and on
   keeping what a person must review small.
2. **Judgment before code.** A person approves a brief, a spec and a plan
   with its interfaces. Rework is cheap there and expensive later.
3. **Enforce, don't ask.** A rule that must always hold is a tool setting,
   a check or a CI gate, never only a sentence in a prompt.
4. **Thin core.** Agents get only what they cannot infer from the repo.
   Every added instruction costs context on every run, so a new rule is a
   check where it can be.
5. **Proportionate.** Three tracks (Quick, Feature, Product) decide how much
   ceremony a piece of work gets.
6. **Generic core, selectable profiles.** Nothing specific to a stack, a
   business domain or one project lives in the core.
7. **Tool-neutral.** The core is plain Markdown in the Agent Skills format
   plus scripts. Only the installer knows each tool's syntax.
8. **Memory lives in files.** Brief, domain, spec, decisions, plans, reviews
   and lessons are in `docs/`; sessions are short and disposable.

## Start

Lintel needs Python 3.10 or later and git, nothing else.

```
git clone https://github.com/aajajim/lintel.git
cd lintel
```

Set up a project, new or existing:

```
python scripts/start.py ../my-shop
```

It asks about fifteen questions (screens, design system, services, database,
hosting), writes the answers in `docs/setup.md`, installs what fits, says
what your machine lacks and what to do next. A new Python service on
PostgreSQL, kept on GitHub, starts from a small application that already
passes its checks, deploys and rolls back; so does an Angular application for
Bitbucket, Jenkins and OpenShift. [Setting up a
project](docs/setting-up.md) shows how a company answers most of it once.

Then open the project in your coding tool and run `/frame` for a new
project, or `/adopt` for an existing one. [Installing and
updating](docs/installing.md) has the details, and says which files are
yours and which are Lintel's.

## The workflows

| When | Run |
|---|---|
| A new project, once, in this order | `/frame`, `/domain`, `/spec`, `/screens`, `/integrate` for each external system, `/skeleton` |
| An existing project, once | `/adopt` |
| Each slice or change | `/plan`, then `/run`, which uses `/build`, `/review` and `/retro`; `/try` what it built; then `/ship` |
| When a release has had time to work | `/measure` |
| An alert from production, or an issue you labelled | `/triage` |
| A defect | `/fix` |
| A change of direction | `/amend` |
| Every few plans | `/tidy` |
| Whenever needed | `/decide`, `/handoff`, `/reprofile` |

A small change does not need all of it: a diff that fits in one sentence is
`/build` alone. You approve the screens and the plan, try the result, approve the merge,
and trigger the deployment; between those, agents work without you. Later, a project may let
the pipeline [merge its smallest changes](docs/using-lintel.md#light-approval). See
[Using Lintel](docs/using-lintel.md).

## What good practice asks, and where Lintel answers

| Practice | In Lintel |
|---|---|
| Put human judgment before the code | `/frame`, `/domain`, `/spec`, `/plan` with `Interfaces`, each approved; vertical slices; `/skeleton` before features |
| Let the person see it and try it | `/screens`: clickable pages approved before the code, which builders match; `/try`: one page per plan with the steps, the expected result and your answer |
| Keep context small and current | one stage per session, one task per fresh builder, an agent file under 100 lines, `docs/` as the record |
| Enforce deterministically | tool settings written by the installer, `check` before commit, `check --full` in CI, each rule proved by breaking it |
| Measure test strength | `test_guard.py`, a mutation tool per language profile, `Proved by:` lines |
| Review independently, in amounts a person can read | fresh-context reviewers, hidden scenarios the builder cannot read, a size limit per plan, a risk level, a review record |
| Secure the agent as well as the application | least access, confined sessions for work nobody watches (`confined.py`), vetting of anything added, content read treated as data |
| Release safely | in the starter: a component list and a signed record per build, verified before it is deployed; a new version tried beside the old one and taken back by itself; required by `rigor/regulated` and `delivery/progressive` |
| Learn whether it worked | `/measure`, `docs/outcomes/`: production results against the brief's success measure, each gap a proposed change; `/triage`: one proposal per alert or labelled issue |
| Fight entropy and learn | `/retro`, `/tidy`, `/fix`, `docs/lessons.md` |
| Keep spec, plans and tests in step | `spec_check.py`: every criterion defined once, planned, and proved by a test that exists |
| Keep documents true | code documentation checked, `README.md` and `docs/architecture.md` updated with the change, `docs_check.py` |
| Measure delivery, and evaluate the instructions | `status.py`: flow, cost per plan, releases and recovery; `evals/` to compare two versions of Lintel |

## Guides

| Guide | Read it to |
|---|---|
| [Setting up a project](docs/setting-up.md) | answer the questions, share a company's answers, check a machine |
| [Starting inside a company](docs/company-starter.md) | build on Bitbucket, Jenkins and OpenShift, and try each version on a laptop first |
| [Installing and updating](docs/installing.md) | install, add a profile, update; know what belongs to whom; see what each coding tool enforces |
| [Using Lintel](docs/using-lintel.md) | follow a project from the first idea to the results of a release |
| [Profiles](docs/profiles.md) | choose a stack, a level of rigor and a way of delivering |
| [What is enforced, and by what](docs/what-is-enforced.md) | understand the checks, the review and the documents kept true |
| [Screens and test books](docs/screens-and-test-books.md) | approve the screens before the code, and try what was built |
| [Seeing where the project stands](docs/status-page.md) | follow a build while it runs |
| [Staged releases](docs/staged-releases.md) | have users accept a release before production |
| [Creating a profile](docs/creating-a-profile.md) | add your own stack, rules or vocabulary |
| [What stays stable](docs/stability.md) | know what an update will not break |
| [Limits](docs/limits.md) | know what is not covered or not proved |
| [Developing Lintel](docs/developing-lintel.md) | change Lintel itself, evaluate a change, release a version |

## Limits

Lintel has been tested on small projects only: not on a large codebase, a
large team, or a system long in production. It has one back-end profile and
two tool adapters so far. The [full list](docs/limits.md) says what each
check cannot see.

## License

[MIT](LICENSE). You can use Lintel in any project, open or closed. The files
it installs into your project may be kept, changed and redistributed under
the same terms.
