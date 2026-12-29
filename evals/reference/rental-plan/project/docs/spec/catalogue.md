# Spec area: Catalogue

Prefix: `CAT`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

Models and whether they can be had. Not the machines behind them.

## Acceptance criteria

- AC-CAT-1: WHEN the desk adds a model THE SYSTEM SHALL record its name, group, weight, photo and manual
- AC-CAT-2: WHEN a user searches THE SYSTEM SHALL find models by name, group and use, spelling errors included
- AC-CAT-3: WHEN a model and a period are given THE SYSTEM SHALL say whether it is available for a site, asking other depots when the nearest has none (BR-3)
- AC-CAT-4: WHEN a model weighs more than 3.5 tonnes and the site is not reachable by truck THE SYSTEM SHALL say so before the order (BR-18)
- AC-CAT-5: WHEN a model is marked `scarce` THE SYSTEM SHALL show the desk who has it and until when
- AC-CAT-6: WHEN a model is withdrawn THE SYSTEM SHALL offer its successor
