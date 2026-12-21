Status: resolved
Resolution: `claim_step` receives column-only `UPDATE(name)` privilege to support PostgreSQL row locking.

# CCR 007: Allow claim-row activation locks

## Request

Grant `UPDATE(name)` only on `claim` to `claim_step` in `db/roles.sql`. The
claims service uses `SELECT ... FOR UPDATE` to serialize activation on the claim
row; PostgreSQL requires UPDATE privilege for this lock mode, even though the
service never updates claim columns.

## Why

Without this privilege, PostgreSQL rejects activation before the claim can be
consumed. The service must hold an exclusive row lock so concurrent requests
cannot both activate the same claim.

## Invariant

P2 continues to delete claims after activation and never updates claim fields.
The grant is limited to the unused `name` column, only supports the row lock,
and does not change application queries. `officer_app` retains INSERT-only
access on `claim`.
