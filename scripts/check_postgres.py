#!/usr/bin/env python3
import os
from pathlib import Path
import sys

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
load_dotenv(ROOT / ".env", override=False)
os.environ["DB_ENGINE"] = "postgres"
os.environ["DJANGO_ENV"] = "test"

from audit_schema import main as audit_schema
from check_db_roles import main as check_db_roles


def main():
    schema_result = audit_schema()
    if schema_result:
        return schema_result
    return check_db_roles()


if __name__ == "__main__":
    raise SystemExit(main())
