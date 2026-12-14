#!/usr/bin/env python3
"""Check every spec.yaml and the template against schemas/spec.schema.json."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import spec_lib


def main() -> int:
    if "--self-test" in sys.argv:
        spec_lib.self_test()
        print("self-test ok")
    _specs, errors = spec_lib.validate_repository()
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("schema validation ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
