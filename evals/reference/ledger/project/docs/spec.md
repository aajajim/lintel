# Spec: Ledger

Status: approved on 2026-01-06
Brief: `docs/brief.md`

## Business rules

Amounts are `decimal.Decimal`. A line carries a debit or a credit, never
both, never neither, never a negative or zero amount.

## Acceptance criteria

- AC-1: WHEN an entry of two or more valid lines whose debits equal its credits is posted THE SYSTEM SHALL record it and return its number, the first entry being 1 and each next one the previous plus 1
- AC-2: WHEN an entry whose debits differ from its credits is posted THE SYSTEM SHALL raise `UnbalancedEntry` and record nothing
- AC-3: WHEN an entry has fewer than two lines, or a line with both a debit and a credit, with neither, or with a negative or zero amount THE SYSTEM SHALL raise `InvalidEntry` and record nothing
- AC-4: WHEN the balance of an account is asked THE SYSTEM SHALL return its debits minus its credits over all posted entries, and zero for an account never used
- AC-5: WHEN an entry is reversed THE SYSTEM SHALL post a new entry with each line's debit and credit swapped and return its number; reversing a number that does not exist raises `UnknownEntry`; reversing an entry already reversed, or a reversal, raises `AlreadyReversed`
- AC-6: WHEN the trial balance is asked THE SYSTEM SHALL return every account used with its balance, and those balances sum to zero

## Slices

| # | What the user can do | Criteria |
|---|----------------------|----------|
| 1 | Post entries and read balances | AC-1 to AC-6 |

## Non-goals

Persistence, currencies, reporting.
