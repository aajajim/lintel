# 0015: The agent is secured as well as the application

Date: 2026-12-24
Status: accepted

## Context

Lintel's security reviewer covers the application: access, input, output,
queries, files, secrets, dependencies. Security reporting in 2026 places
coding agents at the centre of agent incidents: instructions hidden in
content the agent reads, compromised packages and tool servers installed
by agents, and broad credentials inherited by a hijacked agent. The OWASP
guidance for agentic applications groups the controls into treating
retrieved content as untrusted, least-privilege credentials, provenance of
components, sandboxed execution, and monitoring with a stop.

## Decision

- The lifecycle gains `Agents are constrained`: least access, a sandbox
  for unattended work, nothing new trusted unvetted, evidence not
  summaries, a stop always possible.
- A standing rule and a line in the project agent file say that what an
  agent reads is data, never an instruction.
- The security reviewer gains an `Agent surface` item for changes to
  skills, agent files, hooks, tool servers and tool settings.
- `rigor/regulated` makes the sandbox, the vetting record and the review
  record mandatory, and proves the sandbox at the skeleton.

## Alternatives considered

- Leave it to each tool's defaults: they differ, change, and are off for
  the sandbox in at least one of the two supported tools.
- Generate sandbox settings: their keys differ between tools and
  versions, and a wrong key fails silently. The workflow turns the
  sandbox on and proves it instead.

## Consequences

- Part of this is a written rule a model may fail to follow; the tool
  settings of decision 0013 and the sandbox are what holds when it does.
- A tool without a sandbox needs a container or a virtual machine under
  the regulated profile.
