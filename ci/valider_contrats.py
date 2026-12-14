import json
import sys
from pathlib import Path

import yaml
from graphql import build_schema
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"
CHECKS = {
    "openapi/*.yaml": lambda text: validate(yaml.safe_load(text)),
    "graphql/*.graphql": build_schema,
    "events/*.json": lambda text: Draft202012Validator.check_schema(json.loads(text)),
}

failures = 0
for pattern, check in CHECKS.items():
    for path in sorted(CONTRACTS.glob(pattern)):
        try:
            check(path.read_text(encoding="utf-8"))
            print(f"ok    {path.relative_to(CONTRACTS)}")
        except Exception as error:
            failures += 1
            print(f"ÉCHEC {path.relative_to(CONTRACTS)} : {str(error).splitlines()[0]}")

sys.exit(1 if failures else 0)
