# Architecture Notes

## Domain Values

Prices and quantities use `Decimal`. Constructors reject non-finite and non-positive values before an intent reaches risk evaluation. Identifiers and symbols are validated at the boundary.

## Layered Risk

The OMS evaluates a core portfolio gate and then an independently configured gateway hard-risk gate. Both must accept an intent. The recording gateway receives only accepted intents, allowing tests to prove that a rejection creates no external side effect.

The sample does not dynamically merge limits. A deployment should validate configuration so downstream limits are equal or stricter, and fail startup when they are not.

## Idempotency

Each client order ID maps to a canonical SHA-256 fingerprint. Retrying the same intent returns the stored outcome. Reusing the ID for a changed account, symbol, side, quantity, or price returns `IDEMPOTENCY_CONFLICT`.

Rejected outcomes are also stored. This prevents a retry from bypassing a prior risk decision merely because configuration or portfolio state changed later.

## State Machine

Order changes go through a small transition table. Filling requires a positive delta, accumulated fill cannot exceed requested quantity, and `FILLED` requires the accumulated amount to equal the request.

## Audit Chain

Every audit entry commits to its sequence, previous hash, event type, actor, and canonical payload. Verification detects payload edits, reordering, deletion from the middle, or a changed previous hash.

## Production Extensions

- PostgreSQL constraints and transactionally stored idempotency records;
- transactional outbox for downstream delivery;
- exchange reconciliation and unknown-submission recovery;
- account-scoped authorization and immutable audit storage;
- distributed locks or fencing where multiple writers exist;
- metrics, tracing, integration tests, and fault injection.

