# Plan 0001: Ledger

Status: approved on 2026-01-07
Work: slice 1 of the spec
Criteria: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6
Size: 4 tasks, about 120 changed lines outside tests

## Approach

One module, `ledger/core.py`, re-exported by `ledger/__init__.py`. Entries
are kept in a list in memory; lines are frozen dataclasses. Rejected: a
dictionary per entry, which would let callers change posted data.

## Interfaces

```python
from decimal import Decimal

class InvalidEntry(Exception): ...
class UnbalancedEntry(Exception): ...
class UnknownEntry(Exception): ...
class AlreadyReversed(Exception): ...

@dataclass(frozen=True)
class Line:
    account: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")

class Ledger:
    def post(self, lines: list[Line], memo: str = "") -> int: ...
    def balance(self, account: str) -> Decimal: ...
    def reverse(self, number: int) -> int: ...
    def trial_balance(self) -> dict[str, Decimal]: ...
```

All six names are importable from `ledger`.

## Reuses

Nothing yet.

## Files

`ledger/core.py`, `ledger/__init__.py`, `tests/test_ledger.py`.

## Tasks

- [ ] 1. Lines and posting a balanced entry (AC-1, AC-3). Done when: `python tools/check.py`
- [ ] 2. Refusing an unbalanced entry (AC-2). Done when: `python tools/check.py`
- [ ] 3. Balances and trial balance (AC-4, AC-6). Done when: `python tools/check.py`
- [ ] 4. Reversal (AC-5). Done when: `python tools/check.py`

## Needs agreement

Nothing.

## Out of scope

Persistence.

## Progress
