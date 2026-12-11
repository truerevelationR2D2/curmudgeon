## Semantic navigation

This index maps common tasks to the repository's entry points. Source files and
their local documentation remain authoritative.

| Need | Start here | Related |
|---|---|---|
| Understand the product and review contract | `README.md` | `plugin/skills/review/SKILL.md` |
| Change behavior or contribute a scanner | `CONTRIBUTING.md` | `plugin/skills/review/scripts/AGENTS.md` |
| Add a regression test | `plugin/tests/AGENTS.md` | `plugin/tests/run_tests.py` |
| Add a declarative scan rule | `plugin/skills/review/rules/README.md` | `plugin/skills/review/rules/core-extra.json` |
| Work on the evaluation corpus | `eval/README.md` | `eval/AGENTS.md` |
| Understand command skills | `plugin/skills/` | `plugin/skills/AGENTS.md` |
| Validate plugin metadata | `.claude-plugin/` and `plugin/.claude-plugin/` | `project-context.yaml` |
| Find repository-wide coding guidance | `AGENTS.md` | `CONTRIBUTING.md` |
| Find reusable scaffolds | `templates/README.md` | `templates/index.json` |

The machine-readable companion is `SEMANTIC_INDEX.json`. It intentionally
contains paths and summaries only; it has no embeddings or copied source text.
