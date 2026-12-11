## Review scripts

These Python scripts implement the evidence, safety, and counting contracts.
Preserve Python 3.9 compatibility and cross-platform behavior. Keep failures
explicit; do not silently turn an unavailable or failed check into a pass.
Behavior changes require a regression case in `plugin/tests/cases_N.py`.
