## Domain index

### Evidence-first review

- `plugin/skills/review/SKILL.md`: review workflow and evidence requirements.
- `plugin/skills/review/references/finding-record.md`: finding output contract.
- `plugin/skills/review/scripts/critic_merge.py`: deterministic counting.

### Safety and privacy

- `plugin/hooks/`: guard and lifecycle behavior.
- `plugin/skills/review/scripts/scan_secrets.py`: secret scanning.
- `plugin/skills/review/references/modules/`: opt-in network, browser, and
  mutation features.

### Regression testing

- `plugin/tests/cases_N.py`: behavior regression tests.
- `plugin/tests/run_tests.py`: offline test harness.

### Evaluation and measurement

- `eval/`: fixtures, clean twins, decoys, labels, and benchmark tooling.
- `eval/score.py`: precision, recall, impact, and gate measurements.
- `eval/golden.py` and `eval/replay.py`: deterministic regression checks.
