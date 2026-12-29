# 0026: An unattended agent is confined, and proves it

Date: 2026-12-29
Status: accepted

## Context

The lifecycle asked for a sandbox during unattended work and left it to the
person to turn on. Nothing showed whether it was on. Lintel's settings for
Claude Code and Kilo Code had been written from their documentation and never
tried. Trying them showed that:

- in both tools the rules hold for the file tools;
- in Kilo Code a shell command reads `.env` and writes in `.lintel/` all the
  same, and `--auto` answers yes to every rule that asks;
- in Claude Code a sandbox turned on alone still lets the file tools write
  outside the project, and any host be reached, when permission checks are
  bypassed;
- a relative path in Claude Code's sandbox settings starts at the settings
  file, not at the project;
- the Linux sandbox leaves empty files that break `git add -A`.

## Decision

- `confined.py start <tool>` opens the tool with limits written for that
  session, with absolute paths: Claude Code's own sandbox; for Kilo Code,
  which has none, a container.
- `confined.py` alone, from inside, tries to get out and reports what was
  possible. `run` starts with it and stops when it fails.
- Inside those limits every shell command may run. Allowing only what the
  tool can read in full made it refuse, with nobody to ask, commands with
  `$?` or a loop; in a first trial the reviewer could not run its checks.
  The sandbox holds the command, not the reading of it.
- The hosts allowed beyond the package registries are given at the start by
  the person, not kept in a file an agent could edit.
- `tests/real_tools.py` makes the real tools try each rule. A stand-in model
  asks for the calls, so it needs no account and costs nothing. CI runs it.

## Alternatives considered

- Turning the sandbox on in the project's settings: Claude Code would then
  refuse to start on Windows for everyone, watched or not.
- Trusting the tool's statement that its sandbox is on: it does not say what
  the sandbox lets through.
- A container for every tool: works everywhere, but asks each person to build
  an image even where the tool's sandbox does as well.

## Consequences

- A person opens unattended sessions with one more command.
- For a container, the person provides the image and a network that leads
  only to the model and the registries. The check fails until they do.
- The check protects against mistakes, not against an agent that sets out to
  deceive it: the variable it looks for could be set by hand.
- A new version of a tool may change its settings; the CI job uses fixed
  versions, raised on purpose.
