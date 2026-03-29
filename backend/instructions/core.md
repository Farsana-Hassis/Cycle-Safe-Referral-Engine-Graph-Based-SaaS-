# Core Backend Features

This document serves as a reference for the core backend feature rules.

## FastAPI Setup
- Located inside `backend/app/main.py`.
- Includes routers from `backend/app/routers/` to maintain modularity.
- Relies on Pydantic schemas under `backend/app/schemas/` to parse inputs without exposing integer IDs (`BIGINT`).
- Internal UUIDs are the only publicly visible IDs for records, achieving security parity across endpoints.

## Fraud Checks
Before handling a referal in a database transaction, several checks are synchronously performed. All checks reject immediately if failed, raising a 422 Unprocessable Entity error.
1. **Duplicate email**: Ensuring no duplicate email strings against `users.email`.
2. **Self-referral**: Confirming the `referral_code` provided does not correspond to the user signing up.
3. **Velocity limitation**: Limiting signups matching `velocity:{referrer.id}` (TTL 60s) using an atomic `INCR` to prevent spamming.

## Cycle Detection (Critical Path)
- Internals rely strictly on integer ID identifiers.
- **Transaction Safe**: Checked within an open generic `pg_advisory_xact_lock(referrer_int_id)`.
- **First Pass (Cache)**: Relies on Redis caching using keys `ancestors:{referrer.id}` leveraging O(1) membership check.
- **Second Pass (Fallback)**: Relies on PostgreSQL `RECURSIVE CTE` joins checking the `referred_by` integer relations.
- Failed cycle creation produces a `fraud_flag` database entry and defaults the new user to a root tree element.
