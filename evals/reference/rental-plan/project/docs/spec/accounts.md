# Spec area: Accounts

Prefix: `ACC`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

Companies, their users and how they sign in.

## Acceptance criteria

- AC-ACC-1: WHEN the desk adds a company THE SYSTEM SHALL record its name, registration number, invoice address and contract
- AC-ACC-2: WHEN a registration number is already known THE SYSTEM SHALL refuse the company and show the one that has it
- AC-ACC-3: WHEN an administrator adds a user THE SYSTEM SHALL send an invitation that is valid for 7 days
- AC-ACC-4: WHEN a user signs in as `accounts` or `administrator` THE SYSTEM SHALL ask for a second factor
- AC-ACC-5: WHEN a password is wrong 5 times THE SYSTEM SHALL block the user for 15 minutes
- AC-ACC-6: WHEN an administrator removes a user THE SYSTEM SHALL end their sessions at once and keep their name on what they did
- AC-ACC-7: WHEN the last administrator is removed THE SYSTEM SHALL refuse (invariant 9)
- AC-ACC-8: WHEN a site manager is named for a site THE SYSTEM SHALL let them act for that site from then on (BR-7)
- AC-ACC-9: WHEN a user has not signed in for 12 months THE SYSTEM SHALL block them and tell the administrator (BR-28)
