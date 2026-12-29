# Spec area: Messages

Prefix: `MSG`
Status: approved on 2026-03-02
Index: `docs/spec/README.md`

## Scope

What is sent, to whom, by which way.

## Acceptance criteria

- AC-MSG-1: WHEN a message is sent THE SYSTEM SHALL use the user's language
- AC-MSG-2: WHEN an e-mail cannot be delivered THE SYSTEM SHALL tell the administrator of the company
- AC-MSG-3: WHEN a user has chosen text messages THE SYSTEM SHALL send the notice of a window that way too
- AC-MSG-4: WHEN a message has been sent THE SYSTEM SHALL keep it with the order for 2 years
- AC-MSG-5: WHEN the same event is reported twice THE SYSTEM SHALL send one message
- AC-MSG-6: WHEN a user turns a kind of message off THE SYSTEM SHALL no longer send it, invoices and reminders excepted
