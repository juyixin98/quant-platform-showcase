# Repository Guidance

This is a public, synthetic engineering showcase.

- Never add exchange credentials, wallets, private endpoints, customer data, account data, market datasets, trade logs, reports, or strategy parameters.
- Monetary values use `Decimal`, never binary floating point.
- Risk gates may become stricter downstream, never weaker.
- A rejected intent must never reach the gateway.
- Reused idempotency keys must map to the same canonical intent.
- State changes must use the explicit transition table.
- Audit examples must use synthetic payloads and remain hash-verifiable.
- Every behavior change requires a standard-library `unittest` regression test.
- Do not claim profitability, live-trading readiness, or investment performance.

