# Limits

What Lintel does not do, or has not proved.

- Tested on small projects only so far. It has not been proven on a large
  codebase, with a large team, or on a long-running production system.
- The tool settings were tried on Claude Code 2.1.358 and Kilo Code 7.11.3,
  on Linux. macOS and WSL2 are not tried. Kilo Code gets no stop hook, and
  with `--auto` it answers yes to every rule that asks. The commands it runs
  without asking include the check command, which runs the project's code.
- A screen in `docs/screens/` imitates the design system with HTML and CSS;
  the real components may differ. Whether the built screen matches is judged by
  `ux-verifier`, an agent, and by you: no tool compares them.
- A test book proves what you answered, not that you tried. `spec_check.py` sees
  that each criterion has a scenario, not that the scenario is a good one.
- `ready.py` checks commands and addresses, not your rights: it cannot see
  whether the coding tool reaches its model or what you may deploy.
- Permission rules match a tool's own calls. Outside a session opened with
  `confined.py start`, a shell command can still write a protected path;
  `check.py` catches an edit to `.lintel/` at the next check.
- Confinement guards against mistakes. An agent that runs project code can
  still use whatever the project may reach: name few hosts.
- Hidden scenarios test only what the spec says well enough to be tested
  from outside. Code under test runs where the scenarios can be read, so
  code made to look for them would find them: review and a separate
  repository are what stand against that.
- `risk.py` reads names, not meaning. Mark a sensitive path with an
  ordinary name under `Human reads`.
- `test_guard.py` counts assertions and looks for markers; a test rewritten
  with fewer, stronger assertions needs a declared row. It does not judge
  whether an assertion is meaningful; mutation testing and review do.
- The plan limit (10 tasks, 600 lines of logic) is a default for one
  reviewer, not a measured optimum. `change_size.py` recognises comments
  by their usual markers and Python docstrings exactly; a comment inside
  an unusual construct may be counted as logic.
- Documentation checks verify that each parameter, return value, error
  and attribute is described, not that the description is right or
  useful. Examples and comments on critical passages rest on review.
- `/measure` depends on figures a person brings, and `/triage` on evidence
  a person brings. A person starts both.
- The starter's alerts were seen to be raised and withdrawn on a test
  machine and in CI. The step from a staging machine to a GitHub issue was
  tried against a stand-in for GitHub only. GitHub may start a scheduled
  workflow late, or not at all under load: a service people depend on at
  night needs a monitor that calls someone.
- `cost.py` sees the sessions of one machine, not those run in a container,
  and knows no prices. It takes a session to belong to the plan it names
  most often.
- The delivery figures are as true as `docs/release-log.md`.
- The evaluation has two tasks for `/build`, two for `/plan`, and one each
  for `/review`, `/spec` and the hidden scenarios, all in one language and
  none as large as a real product. On them, no workflow made the result more
  correct than a few lines did, except one step of `/plan`; what `/build`
  adds is the link from criterion to test
  ([results](../evals/results/2026-12-29-harder-tasks.md)). The strongest
  model found every conflict of the larger `/plan` task whatever the
  instructions ([results](../evals/results/2026-12-29-independent-checks.md)).
- A hidden scenario can be wrong: in the evaluation, some failed on code
  that was right. Read a failure with `scenarios.py --detail` before
  sending it back.
- Stack profiles describe conventions, structure and required checks. Ready-made
  configuration exists for two combinations, the starters
  `python-fastapi-postgresql` and `angular-fastapi-openshift`; for any other, the skeleton stage creates it
  and proves each rule by breaking it once.
- The starter's deployment and rollback are proved on a CI machine. The step
  over SSH was tried once against a server on the same machine, not yet from
  GitHub Actions to a real staging machine.
- The company starter was deployed, upgraded and rolled back with Podman on
  Linux, and on a Kubernetes cluster with OpenShift's usual restrictions on
  pods. It was not tried on OpenShift itself, with Jenkins, Bitbucket or XL
  Deploy, nor on Windows with WSL2. Its builds have no signed record yet, which
  `rigor/regulated` asks for.
- Its file storage was tried with one S3-compatible server, VersityGW, not with
  a company's own storage or Amazon's. Files go through the service, up to
  10 MB each. Nothing deletes them or scans them for viruses yet: the spec
  decides. The first starter has no working code for files.
- Working code exists for PostgreSQL and S3. Oracle has a profile only, and
  Hive has none; both are possible later.
- A signed build record proves that the pipeline made the image. It does not
  prove that the code is good, and it does not stop someone who can change CI
  on `main` or who holds the key. `build_records.py` knows SSH signatures only.
- Trying a version on a share of the callers was rehearsed with generated
  traffic, not on a service with real users. Under about 200 requests an hour
  there is too little to judge by.
- Updating is tested on small projects, from version 0.11.2 on.
- Light approval has not been used by a real project: none has 50 reviewed
  plans yet. The step that merges was tried against a stand-in for GitHub.
  `approval.py` trusts the review record an agent wrote, and `risk.py` reads
  names, so mark sensitive paths `Human reads` before turning it on.
- One back-end profile and two tool adapters so far.
- `spec_check.py` compares identifiers and names. Two criteria that
  contradict each other in words still need a reader.
- `docs_check.py` verifies links, paths and the architecture Map, not
  meaning. The status page reads documents in the forms the templates
  give; anything else is shown with less detail, not with an error.
- `/run` needs a tool whose main session can start agents.
- The acceptance test book keeps answers in the tester's browser until
  they export. Results travel as files, not through a server.
