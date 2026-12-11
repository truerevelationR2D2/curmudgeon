## Evaluation corpus

This directory contains intentionally flawed applications, clean twins,
decoys, private answer keys, and benchmark records. Keep answer keys out of
reviewer input and use copies of fixtures for runs.

Changes to a lens require a planted-defect fixture, a clean twin, decoys, and an
answer key that `python eval/lens.py` can validate. Benchmark runs can incur
model cost; do not start them without explicit user approval.
