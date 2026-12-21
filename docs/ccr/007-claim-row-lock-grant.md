# CCR 007: Allow claim-row activation locks

## Request

Grant `UPDATE` on `claim` to `claim_step` in `db/roles.sql`. The claims service
uses `SELECT ... FOR UPDATE` to serialize activation on the claim row; PostgreSQL
requires `UPDATE` privilege for this lock mode, even though the service never
updates claim columns.

## Why

Without this privilege, PostgreSQL rejects activation before the claim can be
consumed. The service must hold an exclusive row lock so concurrent requests
cannot both activate the same claim.

## Invariant

P2 continues to delete claims after activation and never updates claim fields.
The grant exists only to support the row lock and does not change application
queries.
