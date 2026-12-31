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

A finding counts when it points inside the keyed function and names the bug. The pilot showed that a line key undercounts: reviewers often cite the line where a bug shows, not the line the fix changed. For ho01 to ho10 the function key was written after the pilot ran, so for those cases only `key-line.json` is a key written before any run. For ho11 to ho25, `key.json` was written before any run. For ho26 to ho41 it was written after the runs of 21 December 2026, and its words were adjusted until it agreed with that day's blind labels, so a count on those runs has to come from the blind judging, not from the key. The same goes for ho42 to ho58 and the runs of 23 December 2026. Reports give the key's count and a blind adjudication.

## Running them

```
python3 eval/deathmatch.py plan --arms curmudgeon,curmudgeon-lite,plain-claude --tasks ho01,ho01-clean
python3 eval/deathmatch.py run --yes-spend --arms ... --tasks ...   # paid model calls
```

Each `hoNN` task is the bug file; each `hoNN-clean` task is its clean control, scored as a clean twin.

## Results

ho26 to ho58 were fixed in November and December 2026. That is after Sonnet 5.6's October training cutoff, which most of ho01 to ho25 are not.

The first run of ho01 to ho25, with the full and lite tiers and plain Claude, is written up in [`results-2026-12-08.md`](results-2026-12-08.md), with its labels and adjudications in `results-2026-12-08/`.

A later match on Sonnet 5.6, plain Claude against the lite tier on 24 other bugs, is in [`results-2026-12-24.md`](results-2026-12-24.md), with every labelled finding in `results-2026-12-24.json`. `match_stats.py` recomputes its numbers. Those 24 cases (dm01 to dm24) are listed there by repository and commit, and have no folder here.

The same match with the whole project to read, on 24 more bugs (wp01 to wp24, also listed by repository and commit), is in [`results-2026-12-26.md`](results-2026-12-26.md) and `results-2026-12-26.json`.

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
| ho26 | hono | MIT | `writeSSE()` doesn't check `retry` for line breaks, so it can inject extra event-stream fields. |
| ho27 | hono | MIT | `getMimeType()` returns an inherited `Object` member for a file ending in `.constructor`. |
| ho28 | hono | MIT | The method override ignores a form whose `Content-Type` isn't all lowercase. |
| ho29 | hono | MIT | A path parameter can turn `/:a/...` into `//host/...` and send the request to another host. |
| ho30 | valibot | MIT | String cache keys aren't escaped, so different inputs can share a key. |
| ho31 | fastify | MIT | `false`, a valid JSON Schema, is rejected as a missing body schema. |
| ho32 | fastify | MIT | A headers schema with a registered `$id` is validated without lowercasing its names. |
| ho33 | qs | BSD-3-Clause | `arrayFormat: 'comma'` writes `['']` as `null`. |
| ho34 | tinydb | MIT | `fragment()` queries on different fields share a cache entry. |
| ho35 | packaging | Apache-2.0 or BSD-2-Clause | A group that includes itself under another spelling is reported as a two-group cycle. |
| ho36 | h3 | MIT | An `If-Modified-Since` that isn't a valid HTTP date is honoured, not ignored. |
| ho37 | h3 | MIT | `requireContentType()` accepts malformed and wildcard media types. |
| ho38 | immer | MIT | A patch path through a symbol key turns the symbol into a string. |
| ho39 | omegaconf | BSD-3-Clause | `ListConfig.index()` fails on negative or out-of-range bounds that `list.index()` accepts. |
| ho40 | Python-Markdown | BSD-3-Clause | The toc extension crashes on a heading whose `id` has no value. |
| ho41 | tomlkit | MIT | `dumps()` writes a `str` subclass's `__str__` text, not its characters. |
| ho42 | marked | MIT, with a BSD-3-Clause notice for the original Markdown | The inline lexer keeps half of an emoji (one surrogate) as the previous character. |
| ho43 | vitest | MIT | Opening a trace always moves the details panel to the bottom, even when one is already open. |
| ho44 | packaging | Apache-2.0 or BSD-2-Clause | Deeply nested marker parentheses raise RecursionError, not InvalidMarker. |
| ho45 | valibot | MIT | `multipleOf(0n)` throws a RangeError and reports no issue. |
| ho46 | fastify | MIT | Listening on `0.0.0.0` crashes the process where the interface list can't be read. |
| ho47 | packaging | Apache-2.0 or BSD-2-Clause | A prerelease of lock version 2 is accepted as a supported 1.x file. |
| ho48 | fastify | MIT | The string `'false'` for a boolean router option turns it on in the router. |
| ho49 | axios | MIT | The fetch adapter sets a default `User-Agent` in browsers; Firefox and Safari send it, which forces a CORS preflight. |
| ho50 | packaging | Apache-2.0 or BSD-2-Clause | A LicenseRef holding a Kelvin sign (U+212A) passes the ASCII check and is returned as it came. |
| ho51 | vitest | MIT | V8 coverage leaves out the user's own declarations that read a property of an import. |
| ho52 | peewee | MIT | `distance()` on an int8 or bit column is read as float32. |
| ho53 | axios | MIT | The `Content-Encoding` header shortcuts are never registered. |
| ho54 | immer | MIT | A draft placed in a new `Set` stays in it after `produce()` finishes. |
| ho55 | zod | MIT | A `$ref` pointing inside a definition returns the whole definition. |
| ho56 | axios | MIT | A throwing progress callback leaves the source stream open. |
| ho57 | Python-Markdown | BSD-3-Clause | A boolean option on a fenced block raises TypeError when `codehilite` isn't enabled. |
| ho58 | js-yaml | MIT | An empty string is written with no quotes in schemas that don't read empty as null. |
