# Sanitization Record

## Boundary

This is a new directory with a new Git history. It is not a clone, filtered branch, export, or mirror of the source project.

## Excluded From the Source Project

- `.env.local` and every local credential or configuration file;
- exchange, wallet, RPC, AI-provider, database, Redis, and webhook credentials;
- real-exchange and live-order examples;
- market datasets, reports, backtests, paper-trading output, and runtime logs;
- strategies, thresholds, signals, model prompts, and research parameters;
- account, tenant, KYC, billing, compliance, or personally identifying records;
- deployment topology and private infrastructure identifiers;
- caches, virtual environments, lock caches, generated output, and nested repositories;
- the source `.git` directory and complete commit history.

## Included

- newly written generic domain models;
- an in-memory risk-gated OMS example;
- synthetic fixtures;
- deterministic tests;
- documentation of safety invariants and limitations.

## Claims Policy

This repository may be described as an order-workflow and risk-engineering showcase. It must not be described as proof of trading profitability, a live exchange deployment, or an investment product.

