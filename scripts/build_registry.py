#!/usr/bin/env python3
"""Validate specs and write generated pages plus /api JSON."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import spec_lib


def main() -> int:
    try:
        spec_lib.build_all()
    except spec_lib.ValidationFailed as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
