from apps.authentication.models import AuditEvent


def record_key_list_change(account_id, kind, using="platform"):
    if kind not in {"added", "removed"}:
        raise ValueError("Unsupported key-list event.")
    return AuditEvent.objects.using(using).create(
        kind=f"key_list_{kind}",
        account_id=account_id,
    )
