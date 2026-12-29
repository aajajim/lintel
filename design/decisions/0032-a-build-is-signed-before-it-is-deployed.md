# 0032: A build is signed with an SSH key before it is deployed

Date: 2026-12-29
Status: accepted

## Context

Staging ran whatever file arrived. Nothing said what an image was made of, or
showed that CI had built it. The plan named GitHub's artifact attestations.
For a private repository they need GitHub Enterprise Cloud, and most projects
made with Lintel will be private.

## Decision

- The starter's CI lists the components (Syft, CycloneDX) and writes a build
  record (in-toto, SLSA provenance). A separate job signs the record with an
  SSH key made for this only, so no code of the build runs near the key.
- `release.py` verifies signature, version and digests before it loads the
  image. A person puts the public key on the machine; CI never does.
- `rigor/regulated` requires list and record per release, kept in the
  repository and verified by `build_records.py` in `check --full`.

## Alternatives considered

- GitHub attestations: no key to keep, but paid for private repositories, and
  tied to one host. A public repository may add them.
- cosign: another program on the machine, for the same key to look after.

## Consequences

- Works offline, for public and private repositories, at no cost, and CI
  rehearses it with a throwaway key.
- There is a key to keep and to replace when it leaks.
- It stops an image that was swapped or built elsewhere. It does not stop
  someone who controls the machine, or CI on `main`.
