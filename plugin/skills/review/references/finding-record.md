# Finding record

What every reviewer and verifier writes, and how it reads. Reviewers read this file, not the whole output contract: the teardown's layout (`output-contract.md`) is the lead's job.

## Writing rules (how the review reads)
- The first line is a finding or the banner (in the teardown: the banner, then the verdict line, as `output-contract.md` sets out). No greeting, no summary of what the work does, no praise, no recap, no closer. No "just", "really", "basically", "simply".
- Short sentences, active voice, one term per thing. Code, paths, commands and errors stay exact.
- Never drop "not", "never", "no", "only" or "except" to save words.
- **Security findings and anything irreversible get full, plain sentences**, never shorthand.
- Unsure? Write `q:` and the question. Don't hedge.

## Finding record (what reviewers write, as JSON)
A review file is `{"findings": [ ...finding records... ], "set_aside": [ {"file", "line", "what", "guard"} ], "sandbox": [ {"scenario", "happens", "result", "how"} ]}`; `sandbox` holds one line per scenario from `sandbox.md` (result "holds" or the finding's title, how driven or traced), numbered SB1, SB2 ... by the script into `.critic/counts.md`; a plain list of findings is still accepted. `impact` is Critical, High, Medium, Low or Nit (`rubrics.md`): a Nit is listed under Nits and never counted, so use it for anything true that is not a failure. `set_aside` lists candidates the reviewer dropped and the guard it relied on: logged in the tally, never counted. `coverage` (`read`, `not_reached`: file paths) is how the script computes the Not reviewed line.

| Field | Meaning |
| --- | --- |
| `category` | Short kind of problem: xss, data-loss, race, a11y-focus, domain-leak, claim, ai-tell… |
| `impact` | Critical, High, Medium, Low or Nit (see `rubrics.md`; Nits are listed, never counted) |
| `file`, `line` | Where. For a UI finding with no line, the file that renders it |
| `quote` | The code or text, **copied exactly** from the file (case and quote marks as written), starting on `line`: at least 12 characters, including a name. A multi-line quote is its lines in order. Required whenever the finding names a line of a text file, Lows included (not Nits). The merge script rejects a shorter quote or one with no line, and retracts a finding whose quote isn't at its line (one line either way is allowed) |
| `title` | One line: the problem |
| `evidence` | What was checked and seen (scripted ids, sandbox lines, file:line) |
| `failing_case` | The concrete input or sequence, and the wrong result. Required for Critical, High, Medium and Low (not Nit) |
| `verified` | `executed` (you ran it and saw it fail), `traced` (followed the code path), or `inferred` |
| `remediation` | The structural fix, in one or two sentences |
| `security` | Optional. `true` when the finding is a security problem whatever its words (tenant isolation, access control). It only ever adds the security rules: refuting it, or taking it below High, then needs `attacker`, `gain` and a listed `reason` (03 §5.57.8). Findings whose category or title name a security problem get those rules anyway |
| `requirement` | Optional. What the finding rests on when it is about intent or behaviour: `{"basis": "stated", "where": "docs/spec.md:12"}` when a document says it (the script checks the line exists), or `{"basis": "inferred", "why": "what you inferred it from"}`. A finding that rests on an inferred requirement is capped at Medium by the script: inferred is never presented as stated |
| `parts` | Optional. When one finding holds a second problem that needs its own fix, list it here instead of in the title or text: `[{"file", "line", "quote", "title", "evidence", "failing_case", "remediation"}, ...]`, at most 5. Each part becomes a finding of its own before the vote, quote-checked and verified like any finding, so it counts with the reviewers who raised it on its own. A part takes the finding's `category`, `impact`, `verified` and `security` unless it gives its own; give it its own `remediation`, since it needs its own fix. A part your stop hook finds broken is sent back to you to correct (03 §5.57 item 64) |
| `difficulty`, `exploit_scenario`, `fix_short`, `fix_long` | Audit mode (after Trail of Bits' report format): how hard the failure is to trigger (Low, Medium or High), who could trigger it and how, the quick fix, and the lasting fix (often a rule file or a test that keeps the bug class out). Optional elsewhere |

Group one issue found in several places into one record. Stable ids are made from the file, category and quote, so the same issue keeps its id across runs.
