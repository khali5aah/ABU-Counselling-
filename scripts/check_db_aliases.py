#!/usr/bin/env python3
import ast
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
QUERY_METHODS = {
    "all",
    "bulk_create",
    "bulk_update",
    "count",
    "create",
    "delete",
    "exclude",
    "exists",
    "filter",
    "first",
    "get",
    "get_or_create",
    "last",
    "order_by",
    "prefetch_related",
    "select_for_update",
    "select_related",
    "update",
    "update_or_create",
    "values",
    "values_list",
}
SKIP_PATHS = {
    Path("apps/authentication/services.py"),
    Path("apps/authentication/views.py"),
    Path("apps/authentication/serializers.py"),
    Path("apps/authentication/providers.py"),
}
SKIP_DIRS = {
    ".venv",
    "__pycache__",
    "cases",
    "migrations",
    "registrations",
    "tests",
    "venv",
}


def attribute_chain(node):
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        return attribute_chain(node.value) + [node.attr]
    if isinstance(node, ast.Call):
        return attribute_chain(node.func)
    return []


def expected_alias(path):
    if path.parts[0] == "officer":
        return "officer"
    if path.parts[0] == "claims":
        return "claims"
    if path == Path("apps/authentication/m3_views.py"):
        return "platform"
    return "platform"


def check_file(path):
    relative = path.relative_to(BACKEND)
    if relative in SKIP_PATHS or any(part in SKIP_DIRS for part in relative.parts):
        return []

    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
    expected = expected_alias(relative)
    violations = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        chain = attribute_chain(node.func)
        if "objects" not in chain:
            continue
        method = chain[-1] if chain else ""
        if method == "create_user":
            using = next((kw.value for kw in node.keywords if kw.arg == "using"), None)
            if using is None:
                violations.append(
                    f"{relative}:{node.lineno}: create_user must name its database alias"
                )
            elif isinstance(using, ast.Constant) and using.value != expected:
                violations.append(
                    f"{relative}:{node.lineno}: uses {using.value!r}, expected {expected!r}"
                )
            continue
        if method not in QUERY_METHODS:
            continue
        if "using" not in chain:
            violations.append(
                f"{relative}:{node.lineno}: ORM query does not specify using()"
            )
            continue
        using_call = next(
            (
                current
                for current in ast.walk(node.func)
                if isinstance(current, ast.Call)
                and attribute_chain(current.func)[-1:] == ["using"]
            ),
            None,
        )
        if using_call and using_call.args:
            argument = using_call.args[0]
            if isinstance(argument, ast.Constant) and argument.value != expected:
                violations.append(
                    f"{relative}:{node.lineno}: uses {argument.value!r}, expected {expected!r}"
                )

    return violations


def main():
    violations = []
    for path in sorted(BACKEND.rglob("*.py")):
        violations.extend(check_file(path))
    if violations:
        print("\n".join(violations), file=sys.stderr)
        return 1
    print("Database alias scan passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
