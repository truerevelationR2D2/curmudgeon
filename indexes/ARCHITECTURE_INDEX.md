## Architecture

### Package and plugin metadata

- `.claude-plugin/marketplace.json` describes the repository marketplace.
- `plugin/.claude-plugin/` describes the distributable plugin.

### User-facing skills and agents

- `plugin/skills/` contains the review, fix, gate, and update commands.
- `plugin/agents/` contains reviewer, verifier, detector, and dedup briefs.
- `plugin/skills/review/references/` contains evidence contracts and optional
  feature guidance.

### Runtime and orchestration

- `plugin/hooks/` implements lifecycle, guard, and session event behavior.
- `plugin/skills/review/scripts/` implements scan, map, tally, verification,
  ledger, and report behavior.
- Counting and impact decisions are kept in scripts rather than prompts.

### Validation and evaluation

- `plugin/tests/` runs the offline regression suite with a custom harness.
- `plugin/evals/` contains Claude Code plugin behavior cases.
- `eval/` contains development-only benchmark fixtures, labels, answer keys,
  and scoring tools; it is not reviewer input.

### Repository intelligence

- `AGENTS.md` files provide scoped contributor and agent context.
- `project-context.yaml` records stack, layout, and validation commands.
- `indexes/` provides navigation aids; `templates/` catalogs project-specific
  scaffolds.
- `.vscode/` provides editor recommendations, tasks, and debugging entries.
