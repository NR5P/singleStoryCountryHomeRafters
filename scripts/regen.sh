#!/usr/bin/env bash
# Regenerate every output (sheets, model, estimate, build book, walkthrough, explorer) and run every check.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY scripts/make_options.py plans >/dev/null
$PY scripts/make_structure.py plans/structure >/dev/null
$PY scripts/make_elevations.py plans >/dev/null
$PY scripts/make_site.py plans >/dev/null
$PY scripts/model.py 3D-model | head -1
$PY scripts/make_mep.py plans/mep >/dev/null
$PY scripts/make_connectors.py plans/structure | tail -1
$PY scripts/make_cover.py plans >/dev/null
$PY scripts/make_plan_set.py | tail -1
$PY scripts/make_power_packet.py
$PY scripts/check_clashes.py | tail -1
$PY scripts/check_electrical.py | tail -1
$PY scripts/check_layout.py | tail -1
$PY scripts/check_model.py | tail -1
$PY scripts/check_plumbing.py | tail -1
$PY scripts/check_walk.py | tail -1
$PY scripts/make_explorer.py explorer | tail -1
$PY scripts/make_estimate.py cost-estimate >/dev/null
$PY scripts/make_build_book.py build-book | tail -1
$PY scripts/make_walkthrough.py walkthrough | tail -1
$PY -c "
import sys; sys.path.insert(0, 'scripts'); import structure as S
bad = [c for c in S.checks() if c[2] > 1 or c[3] > 1]
print('structure checks over 100%:', [c[0] for c in bad] or 'none', '| footing clearances:', S.footing_clearances() or 'ok')"
