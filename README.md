# Risk-Gated Order Workflow Showcase

[![CI](https://github.com/juyixin98/quant-platform-showcase/actions/workflows/ci.yml/badge.svg)](https://github.com/juyixin98/quant-platform-showcase/actions/workflows/ci.yml)

A dependency-free, sanitized Python project demonstrating safety patterns for order-management and other high-integrity workflows:

- exact `Decimal` values for quantities and prices;
- core and gateway risk gates with fail-closed behavior;
- idempotent client order IDs and payload-conflict detection;
- explicit order-state transitions;
- rejected-order isolation from the external gateway;
- append-only SHA-256 audit chaining;
- recursive secret redaction;
- deterministic standard-library tests.

Every identifier and payload is synthetic. This repository contains no strategy, market dataset, trade log, wallet, exchange key, private endpoint, customer record, production configuration, performance report, or source Git history.

## Why This Exists

Order workflows cross multiple failure boundaries: validation, portfolio risk, gateway risk, external submission, partial fills, retries, and cancellation. Small inconsistencies can cause duplicate submissions or invalid state. This sample makes the important invariants explicit and testable without connecting to a market.

## Architecture

```mermaid
flowchart LR
    I[Order intent] --> K{Known client ID?}
    K -->|Same payload| D[Return stored result]
    K -->|Different payload| C[Reject conflict]
    K -->|New| S[Core risk gate]
    S -->|Reject| A[Audit rejection]
    S -->|Accept| H[Gateway hard-risk gate]
    H -->|Reject| A
    H -->|Accept| G[Recording gateway]
    G --> O[SUBMITTED order]
    O --> T[Explicit state transitions]
    T --> L[Hash-chained audit events]
```

See [docs/architecture.md](docs/architecture.md) for decisions and limitations.

## Quick Start

Requirements: Python 3.11 or newer. No third-party package is required.

```bash
python -m compileall -q quant_showcase tests
python -m unittest discover -s tests -v
python -m quant_showcase.demo
```

## Project Structure

```text
quant_showcase/
  models.py       exact domain values and order models
  risk.py         independently configured risk gates
  oms.py          idempotency, submission, and state transitions
  audit.py        append-only hash chain
  redaction.py    recursive sensitive-field redaction
  demo.py         deterministic demonstration
tests/            focused regression tests
docs/             architecture and sanitization record
```

## Demonstrated Invariants

1. A client order ID cannot be reused for a different intent.
2. A rejection at either risk layer produces no gateway submission.
3. The gateway risk limit cannot silently inherit a looser core decision.
4. Filled quantity never exceeds requested quantity.
5. Terminal orders cannot transition to a new active state.
6. Editing any recorded audit payload breaks chain verification.

## Limitations

This is an educational portfolio artifact, not a trading system. Storage and the gateway are in memory. It performs no networking, market-data processing, account authentication, execution, or profitability analysis.

## License

MIT

