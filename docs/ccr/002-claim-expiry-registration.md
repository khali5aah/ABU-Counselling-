Status: resolved
Resolution: Officer registration synchronously expires stale claims through the claims service before its officer-only insert transaction.

# CCR 002: Expired claim versus officer insert-only permission

## Conflict

The officer registration transaction may only INSERT into `claim` and must
return `claim_already_waiting` when `(type, phone_number)` violates the unique
constraint. The shared contract also says an expired claim counts as
non-existent, but the officer role cannot SELECT or DELETE an expired claim
before inserting its replacement.

## Temporary behavior

P1 reports the unique-constraint conflict as `claim_already_waiting`. The
hourly expiry job will remove the expired claim; after that, the officer can
retry. This preserves the database permission boundary and is safe, but an
expired row awaiting cleanup can delay re-registration.
## Decision needed

Clarify whether the expiry job must run synchronously before registrations or
whether expired claim rows may temporarily block a new insert.
