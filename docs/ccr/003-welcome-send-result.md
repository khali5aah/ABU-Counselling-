Status: resolved
Resolution: The registration response includes `welcome_message_sent` so the officer UI can report a failed post-commit SMS without exposing claim details.

# CCR 003: Welcome message result field

## Conflict

The officer API response is specified to contain `registry_id` only, while the
officer UI must display a different message when the post-commit welcome SMS
fails. The UI cannot distinguish delivery success from failure without a
result signal.

## P1 proposal

Return `welcome_message_sent: true|false` alongside `registry_id`. This does
not expose claim IDs, counts, or status.
