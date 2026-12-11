## Template catalog

This directory contains parameterized starting points for Curmudgeon-specific
code, scanner rules, and project documentation. Source templates use
Handlebars-style `{{VARIABLE_NAME}}` placeholders. No renderer is bundled;
replace values using a renderer that preserves valid Python, JSON, or Markdown.

### Available templates

| Template | Purpose |
|---|---|
| `code/python-module.py.hbs` | Small Python module scaffold |
| `tests/script-test-case.py.hbs` | Regression case for the custom test harness |
| `rules/review-rule.json.hbs` | Declarative scanner rule |
| `specifications/requirements.md.hbs` | Testable requirement record |
| `specifications/design.md.hbs` | Lightweight implementation design |
| `specifications/tasks.md.hbs` | Trackable implementation tasks |

`index.json` is the template catalog. Its structure is checked by
`schemas/template-manifest.schema.json`. For each template, `variables` lists
the required placeholder names. Values inserted into JSON strings must be
JSON-escaped; Python identifiers must be valid identifiers.

Templates are starting points, not permission to bypass project rules. Behavior
changes still need tests in the highest-numbered `plugin/tests/cases_N.py`.
Every scanner rule needs a focused regression test. Do not copy evaluation
answer keys, labels, or benchmark outputs into generated review input.
