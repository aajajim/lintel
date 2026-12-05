# Pattern: transactional outbox

## Do not use when

Losing or duplicating an occasional message is acceptable, or the other
system can simply read the data itself.

## Conventions

- The business change and the outgoing message are written in one database
  transaction, the message to an outbox table. Nothing calls another system
  from inside a business transaction.
- A separate relay reads the outbox and delivers, marking each message when
  delivery is confirmed.
- Delivery is at least once. Every message carries a unique identifier, and
  every consumer is idempotent on it.
- Messages for one business key are delivered in order.
- A message that keeps failing moves to a dead-letter state after a bounded
  number of attempts, raises an alert, and can be replayed.
- Message shapes are versioned contracts; see the integration template.

## Checks

| Check                                              | Enforced by |
|----------------------------------------------------|-------------|
| Rolled-back transaction leaves no message          | test        |
| Relay crash after send does not lose the message   | test        |
| Duplicate delivery has no second effect            | consumer test |
| Poison message reaches dead-letter and alerts      | test        |
| Outbox backlog is monitored                        | alert       |

## At spec

List in the spec's `Data patterns` table each entity whose changes must be
published, with the receiving system and the event. Each receiving system
has its contract through the `integrate` workflow.

## At review

Check for calls to other systems inside transactions, and for consumers
that are not idempotent.

## When adopted

Find every place that calls another system inside a business transaction
and plan its move to the outbox. Check each consumer for idempotency before
switching it over.
