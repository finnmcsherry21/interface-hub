#!/usr/bin/env bash
# Generate pages and serve the site at http://127.0.0.1:8000/
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/build_registry.py
exec mkdocs serve "$@"
