#!/usr/bin/env bash
# Validate specs, generate pages and API JSON, then build the site.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/validate_specs.py --self-test
python3 scripts/build_registry.py
node scripts/test_search.js
NO_MKDOCS_2_WARNING=1 mkdocs build --strict
