# Held-out cases (SC-85b)

Real bugs that Curmudgeon's authors did not write or plant. Each case is one source file from a permissively licensed library, taken from just before a bug-fix commit made after June 2026 (after the reviewing model's training data ends). The file as fixed is the case's clean control.

This code is third-party. It is kept byte for byte as review evidence. It is not part of Curmudgeon and is not covered by Curmudgeon's MIT licence. Each case folder holds its upstream licence as `LICENSE.upstream`, and a `SOURCE.md` that links the commit.

## What a case folder holds

| File | What it is |
|---|---|
| `bug/<file>` | The file at the fix commit's parent, unchanged. |
| `clean/<file>` | The same file at the fix commit, unchanged. |
| `fix.diff` | The commit's change to that file. |
| `key.json` | The answer key: the function (or class) that holds the bug, as `at` line ranges, and the words a finding must use (`any`). `deathmatch.py` scores with it. |
| `key-line.json` | Cases ho01 to ho10 only: the narrower line key the 8 December 2026 pilot was scored with. |
| `SOURCE.md` | The upstream repository, commit, licence, and which key was written before any run. |
| `LICENSE.upstream` | The library's licence file at the fix commit, verbatim. |

**Keys.** A finding counts when it points inside the keyed function and names the bug. The pilot showed that a line key undercounts: reviewers often cite the line where a bug shows, not the line the fix changed. For ho01 to ho10 the function key was written after the pilot ran, so for those cases only `key-line.json` is a key written before any run. For every later case, `key.json` was written before any run on it. Reports give the key's count and a blind adjudication.

## Running them

```
python3 eval/deathmatch.py plan --arms curmudgeon,curmudgeon-lite,plain-claude --tasks ho01,ho01-clean
python3 eval/deathmatch.py run --yes-spend --arms ... --tasks ...   # paid model calls
```

Each `hoNN` task is the bug file; each `hoNN-clean` task is its clean control, scored as a clean twin.

## Results

The first run of all 25 cases, with the full and lite tiers and plain Claude, is written up in [`results-2026-12-08.md`](results-2026-12-08.md), with its labels and adjudications in `results-2026-12-08/`.

## The cases

| Case | Library | Licence | The bug |
|---|---|---|---|
| ho01 | marshmallow | MIT | The URL validator rejects a fragment after an empty path (`http://host#frag`). |
| ho02 | dateutil | Apache-2.0 and BSD-3-Clause | `yearday=366` resolves to 30 December in a leap year. |
| ho03 | humanize | MIT | `intword()` loses the carry to the next power to floating point. |
| ho04 | tinydb | MIT | `LRUCache` treats a stored `None` as missing. |
| ho05 | js-yaml | MIT | `!!timestamp` maps years 0000 to 0099 to 1900 to 1999. |
| ho06 | axios | MIT | A `*` entry in `NO_PROXY` is ignored. |
| ho07 | dayjs | MIT | `tz()` throws a RangeError on an invalid date. |
| ho08 | cachetools | MIT | Copying an `@cached` wrapper of a callable without `__qualname__` fails. |
| ho09 | validators | MIT | The domain validator allows an underscore in the top-level domain. |
| ho10 | ky | MIT | A mixed-case standard method (`'Post'`) is not uppercased. |
| ho11 | humanize | MIT | `naturaltime`/`precisedelta` raise OverflowError for a far-future date. |
| ho12 | tinydb | MIT | `persist_empty=True` wipes an existing table's documents. |
| ho13 | tinydb | MIT | `Query.any`/`all` treat a string field as a sequence of characters. |
| ho14 | js-yaml | MIT | Empty merge sources never count against `maxTotalMergeKeys`. |
| ho15 | axios | MIT | A negative progress value isn't clamped to 0. |
| ho16 | axios | MIT | A throwing synchronous interceptor's error is swallowed and the request still goes out. |
| ho17 | axios | MIT | An HTTP/2 session is reused after the server sends GOAWAY. |
| ho18 | zod | MIT | The ULID pattern allows a first character above 7. |
| ho19 | pyjwt | MIT | A non-numeric `exp`/`nbf`/`iat` claim raises TypeError, not a PyJWT error. |
| ho20 | boltons | BSD-3-Clause | `Bits` accepts a value one bit too wide (off by one). |
| ho21 | boltons | BSD-3-Clause | `JSONLIterator`: a negative `rel_seek` seeks past the end, and a missing final newline loops at EOF (two keyed defects). |
| ho22 | cachetools | MIT | Growing an existing key evicts for its full size, not the difference. |
| ho23 | sqlparse | BSD-3-Clause | `get_real_name` returns the wrong part for `a.b.c`. |
| ho24 | sqlparse | BSD-3-Clause | A lowercase `as` in `CREATE TABLE ... AS SELECT` is missed. |
| ho25 | ky | MIT | Merging deep-merges an array into an object, leaving stale entries. |
