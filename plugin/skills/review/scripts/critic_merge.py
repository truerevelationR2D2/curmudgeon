#!/usr/bin/env python3
"""Triple-blind merge for Curmudgeon. The counting is done here, in code, never by a model.

usage (from the project root, or set CRITIC_ROOT):
  critic_merge.py tally REVIEW_FILE... [--scan .critic/scan/report.json | --no-scan] [--groups GROUPS.json] [--outside FILE]
                                            blind reviews (JSON, JSONL, or markdown with ```json blocks); --scan adds
                                            the detector's FAIL rows as evidence-backed findings (they are never votes);
                                            --outside adds an outside reviewer's findings (critic_outside.py load): one
                                            extra vote where it agrees with ours, and every finding only it raised is
                                            sent to blind verification, whatever its impact
  critic_merge.py apply [VERDICT_FILE...]   the blind verifiers' verdicts (none: nothing was verified)

Deduplication: two reviewers rarely word the same issue alike, and word overlap can't tell "same issue" from "another
issue in the same file". So tally also writes .critic/dedup-candidates.json: every finding not already merged, listed by file
(no reviewer names, no votes). A dedup agent marks which are the same issue and returns
{"groups": [[raw_id, raw_id, ...], ...]}; run tally again with --groups to count votes on the merged issues.
  critic_merge.py show                      print the current merged findings
  critic_merge.py check                     for CI: read this run's result and exit 0 (nothing blocks), 3 (BLOCK) or 4 (no
                                            finished result to trust, or a DEGRADED one); it writes nothing

tally:
  1. Contract check on every finding (impact, category, file, evidence, failing case, verified tag; a quote of at
     least 12 characters with a name, and a line number, when there is a quote). Failures are rejected with the
     reason, not silently dropped.
  2. Quote check: the quote must start on the cited line or one either side, case and quote marks as written
     (03 §5.56). Otherwise the finding is retracted.
  3. Ledger: a finding the owner marked a false positive (by its stable id) is suppressed, whatever its impact: that
     is an explicit ruling on that exact finding. Not when git tracks .critic/ledger.json: a cloned repository could
     ship rulings, so they are listed in counts.md and hide nothing. Learned memories (patterns from repeated dismissals) never suppress a
     Critical or High finding of any kind.
  4. Cluster the same issue across reviewers; votes = how many reviewers raised it. One reviewer's two findings are
     never one cluster. When the members disagree on the impact (the scan's rule counts), the finding is filed at
     the highest and always verified (impact_split); the verifier may lower it.
     Kept: votes >= 2 of 3, or a single vote with an executed failing case.
     Contested: a single vote at Critical/High that was traced, not executed. It goes to verification.
     Single Medium, or single Low with a checked quote (03 §5.57 item 61), when several reviewers ran: verified, kept only if confirmed.
     Dropped: other single votes. Listed with reasons so drops can be audited.
  5. Writes .critic/verify/<id>.json, one blind packet per finding (the claim and the code only: no teardown, no votes,
     no reviewer names), and .critic/tally.json.
apply:
  Verdicts are confirmed | refuted | downgrade | unclear. A refutation must be concrete: at least 60 characters and
  a file:line that exists (the guard, or the line relying on a platform rule), a run or trace, and no hedging
  (critic_findings.refutation_problem, the same rule the verifier's stop check uses); otherwise it counts as unclear
  and the finding stays. Refuting a Critical also needs the verifier to have run or traced it. A verifier may
  lower an impact, never raise it. Writes .critic/findings.jsonl, .critic/findings.sarif and .critic/counts.md, and
  records every kept finding in the ledger (new, known or regressed)."""
import hashlib, json, math, os, pathlib, re, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import utf8io  # UTF-8 output on Windows too (03 §5.57 item 20)
from critic_findings import is_security, verdict_required, NIT, IMPACTS, extract_findings, norm_code, relocate_quote, fingerprint, quote_check, read_jsonl, refutation_problem, downgrade_problem, confirmation_problem, security_refutation_problem, similar, log_run, append_line, refuse_linked_state, to_sarif, validate, write_jsonl, tokens, scrub, redact_finding_text, write_manifest, strip_workspace_path, _cites_real_line
import safegit  # git without the repository's own commands (03 §5.57 review)

ROOT = pathlib.Path(os.environ.get("CRITIC_ROOT") or __import__("projroot").project_of(os.getcwd())).resolve(); D = ROOT / ".critic"

# Browser results that are measurements (the same page gives the same number) skip verification. Everything else the
# detector reports, such as console errors or controls that seem dead, can come from the test setup, so it is verified.
MEASURED = re.compile(r"^(axe-(?!incomplete)|no-focus-style|not-focusable|focus-obscured|sideways|sr-unnamed|tab-reach|budget-)")

def die(m): print(f"critic_merge: {m}", file=sys.stderr); sys.exit(2)

def verdict_word(cnt):
    """The verdict follows from the counts, never from the lead's choice (audit V08): the release gate's clean-twin floor
    keys on BLOCK, so the word has to mean one thing."""
    return "BLOCK" if cnt.get("Critical", 0) + cnt.get("High", 0) else "CONCERNS" if cnt.get("Medium", 0) + cnt.get("Low", 0) else "CLEAN"

def unconfirmed(rows):
    """What the verdict line says about a BLOCK's Critical and High findings the verifier couldn't settle (D31, 03 §5.57
    item 105): "1 High unconfirmed", or "" when there are none. A scripted measurement isn't the verifier's to settle."""
    n = {k: sum(1 for f in rows if f.get("impact") == k and f.get("verifier") == "unclear" and not f.get("measured")) for k in ("Critical", "High")}
    said = [f"{v} {k}" for k, v in n.items() if v]
    return ", ".join(said) + " unconfirmed" if said else ""

def put(path, text):
    """Write a whole file so a crash never leaves half of it (audit Q23): a temporary file beside it, then a rename."""
    path = pathlib.Path(path); tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try: tmp.write_text(text, encoding="utf-8"); os.replace(tmp, path)
    except OSError:
        try: tmp.unlink()  # a full disk leaves no half-written temporary file behind (SC-84 blind review)
        except OSError: pass
        raise

def norm_path(p):
    p = strip_workspace_path(str(p or "").strip()).replace("\\", "/")
    try:
        q = pathlib.Path(p)
        if q.is_absolute(): p = q.resolve().relative_to(ROOT).as_posix()
    except (ValueError, OSError): pass
    while p.startswith("./"): p = p[2:]
    return p

SCRIPT_KEYS = {"measured", "verifier", "verifier_reproduced", "confidence", "scan_confirmed", "voided_only", "outside_only", "needs_a_run",
               "single_vote", "memory_note", "scan_evidence", "outside_impact", "impact_split", "votes", "votes_ours", "votes_matched", "of", "locations", "raised_by", "voided_from"}  # and every key the tally sets or clears only in some branches (Qodo on #48)  # what only the scripts write on a finding: a reviewer's own row never carries them in (5.6.0 re-review C8: "measured": true read as confirmed)

from critic_findings import MAX_PARTS, PART_INHERITS, PART_DROPPED  # one definition, shared with the reviewer's stop hook (5.10.3 blind round)

def expand_parts(rows):
    """03 §5.57 item 64: a finding may list its `parts`, each a defect of its own with its own file, line, quote, title
    and failing case. Each part becomes a finding of the same reviewer here, before the quote check and the vote, so a
    defect folded into another finding is quote-checked, voted on and verified like any finding (the milestone runs
    lost a planted bug that every reviewer folded into another). A part takes its parent's category, impact, `verified`
    and security flag unless it gives its own; never its place, quote, title, case, remediation or requirement. A broken `parts` value, or more than
    MAX_PARTS, is listed as rejected with the reason; the parent and the parts that are well formed stand."""
    out = []
    for r in rows:
        if not isinstance(r, dict) or "parts" not in r: out.append(r); continue
        parent = {k: v for k, v in r.items() if k != "parts"}; out.append(parent); parts = r.get("parts")
        if parts in (None, []): continue
        if not isinstance(parts, list):
            out.append(dict(parent, _reject=f"its parts are not a list (got {type(parts).__name__}), so none was counted; the finding itself stands")); continue
        for i, x in enumerate(parts):
            if i >= MAX_PARTS:
                out.append(dict(parent, _reject=f"{len(parts) - MAX_PARTS} part(s) past the first {MAX_PARTS} not counted: split the finding instead")); break
            if not isinstance(x, dict):
                out.append(dict(parent, _reject=f"part {i + 1} is not an object, so it wasn't counted")); continue
            x = {k: v for k, v in x.items() if k not in SCRIPT_KEYS and k not in PART_DROPPED}
            out.append(dict({k: parent[k] for k in PART_INHERITS if k in parent}, **x, part_of=str(parent.get("title") or "")[:120], **({"source": parent["source"]} if "source" in parent else {})))
    return out

def reviewer_rows(path):
    """A review's findings without the keys only the scripts set (verdicts are read with load_review, as they are),
    with each finding's `parts` expanded into findings of their own (03 §5.57 item 64)."""
    return expand_parts([{k: x for k, x in r.items() if k not in SCRIPT_KEYS} for r in load_review(path)])

def effort_asked():
    """'max' when the owner asked for maximum reviewer effort for this run (critic_run.py begin --max-effort), else ''."""
    ef = D / "effort.json"
    if ef.is_symlink() or not ef.is_file(): return ""
    try: return "max" if json.loads(ef.read_text(encoding="utf-8")).get("reviewer_effort") == "max" else ""
    except (OSError, ValueError, AttributeError): return ""

def load_review(path):
    p = pathlib.Path(path)
    if not p.exists(): die(f"{path} does not exist")
    text = p.read_text(encoding="utf-8", errors="replace")  # a damaged file is read, never a crash (§5.56 round 3)
    try:
        v = json.loads(text)
        rows = v if isinstance(v, list) else (v.get("findings", [v]) if isinstance(v, dict) else [])  # null, a number or a string holds no findings
        if not isinstance(rows, list): rows = []
    except json.JSONDecodeError:
        rows = extract_findings(text)
        if not rows:  # JSON lines: one bad line costs that line, never the whole review (audit Q20), and it is named
            rows, bad = [], []
            for i, line in enumerate(text.splitlines(), 1):
                if not line.strip(): continue
                try: rows.append(json.loads(line))
                except json.JSONDecodeError: bad.append(i)
            if bad: print(f"critic_merge: {p.name}: line(s) {', '.join(map(str, bad[:10]))}{' and more' if len(bad) > 10 else ''} are not JSON and were left out; the rest of the review counts", file=sys.stderr)
    src = p.stem if p.stem not in ("scan", "outside") else f"file-{p.stem}"  # only scan_rows() and the outside loader name those channels (batch 1 review: a file called scan.json)
    return [dict({k: x for k, x in r.items() if k != "mark"}, source=src) for r in rows if isinstance(r, dict)]  # a review's run marks (the proctor) never travel with its findings; the channel names the source, never the row: a reviewer's "source": "scan" would skip the quote check (ultimate audit Q05)

def not_json(path):
    """Why a verdict file can't be read whole, or "" when it can: not JSON at all, or some JSON lines that aren't.
    load_review still applies what it can read; this only lets the counts say what was lost (SC-84)."""
    try: text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as e: return f"unreadable: {type(e).__name__}"
    if not text.strip(): return ""
    try: json.loads(text); return ""
    except json.JSONDecodeError: pass
    if extract_findings(text): return "not valid JSON; read in part"  # a cut-off answer can still yield some rows: what it lost is named too (SC-84 blind review)
    lines = [x for x in text.splitlines() if x.strip()]; bad = 0
    for x in lines:
        try: json.loads(x)
        except json.JSONDecodeError: bad += 1
    return "" if not bad else "not JSON" if bad == len(lines) else f"{bad} of {len(lines)} lines not JSON"

def inside_root(rel):
    """Findings may only point inside the project: an absolute path, .. or a link out is never read or verified."""
    if not rel: return True
    if pathlib.PurePath(rel).is_absolute() or re.match(r"^[A-Za-z]:[\\/]", rel): return False
    if ".critic" in pathlib.PurePath(rel).parts: return False  # our own state: a verifier sent there would read the reviews, and the review would stop being blind
    try: (ROOT / rel).resolve().relative_to(ROOT); return True
    except (ValueError, OSError): return False

def cell_(t): return str(t).replace("|", "/").replace("\n", " ")

def coverage_report(cov):
    """Not reviewed, computed by script: payload files (from the change map) that no reviewer reports reading, plus any
    file a reviewer says it didn't reach. Unknown when reviewers report nothing."""
    try: payload = [str(x) for x in json.loads((D / "change-map.json").read_text(encoding="utf-8")).get("files", [])]
    except (OSError, ValueError): payload = []
    if not cov["read"] and not cov["not_reached"]: return {"known": False, "payload": len(payload)}
    missing = sorted((set(payload) - cov["read"]) | (cov["not_reached"] - cov["read"]))
    return {"known": True, "payload": len(payload), "read": len(cov["read"]), "not_reviewed": missing}

def ledger():
    try: return json.loads((D / "ledger.json").read_text(encoding="utf-8"))
    except Exception: return {}

_SHIPPED = {}
def ledger_committed():
    """True when .critic/ledger.json may have come with the code (critic_findings.ledger_shipped): its false-positive
    rulings never hide anything (they are listed in counts.md instead). Asked once per ledger state, not once per
    finding (batch 1 review: 363 git calls for a 180-row tally, against 2)."""
    from critic_findings import ledger_shipped
    p = D / "ledger.json"
    try: key = (p.stat().st_mtime_ns, p.stat().st_size)
    except OSError: key = None
    if key not in _SHIPPED: _SHIPPED.clear(); _SHIPPED[key] = ledger_shipped(ROOT)
    return _SHIPPED[key]

MEMORY_HITS = []
def suppressed_by_ledger(f, L):
    """Only the owner's explicit ruling on this exact finding (fp <id>) hides it, and it is still listed under
    "Hidden by your rulings" in counts.md. Learned memories never hide anything: see memory_note."""
    for x in L.get("false_positives", []):
        xid = x.get("id")
        if not xid: continue
        old = (L.get("findings") or {}).get(xid) or {}
        if not old.get("score") and str(f.get("impact", "")).title() in ("Critical", "High"): continue  # a ruling on an id the ledger never scored can't vouch for a Critical or High (ultimate audit V33)
        if old.get("score") and IMP_RANK.get(str(f.get("impact", "")).title(), 2) < IMP_RANK.get(old["score"], 2): continue  # never hide a finding more serious than the one ruled on
        if xid == f.get("id"): return f"known false positive (owner's ruling on this exact finding): {x.get('why', '')}"  # the exact id only: an alias could carry the ruling onto another finding (03 §5.56 item 14)
    return None

def ruling_like(f, L):
    """An owner's false-positive ruling on the same quoted code under another category: shown next to the finding,
    never hiding it (03 §5.56 item 14: an XSS ruling once hid a performance finding on the same line)."""
    from critic_findings import fingerprint2
    mine = fingerprint2(f)
    if not mine: return None
    for x in L.get("false_positives", []):
        old = (L.get("findings") or {}).get(x.get("id")) or {}
        if x.get("id") and mine == fingerprint2({"file": str(old.get("where", "")).rsplit(":", 1)[0], "quote": old.get("quote")}):
            return {"ruling": x.get("id"), "why": str(x.get("why", ""))[:200]}
    return None

def memory_note(f, L):
    """Learned memories ANNOTATE, never hide: a finding that looks like ones the owner dismissed before stays in the
    findings and the counts, with a note naming the earlier reason, so the owner decides in seconds (critic_ledger.py
    dismiss --like N closes them on purpose). No notes on Critical or High findings: a note must never nudge anyone past one.
    The verifier never sees notes; its packet is built from a fixed field list."""
    if f.get("impact") in ("Critical", "High"): return None  # memories come only from Medium/Low dismissals, and only note those
    for i, m in enumerate(L.get("memories", [])):
        if m.get("retired"): continue
        if m.get("file_glob") and not pathlib.PurePath(f.get("file") or "").match(m["file_glob"]): continue
        ft, mt = tokens(f"{f.get('category')} {f.get('title')}"), tokens(m.get("pattern", ""))
        if mt and len(ft & mt) / max(1, len(mt)) >= 0.6:
            MEMORY_HITS.append(i + 1); return {"memory": i + 1, "reason": m.get("reason"), "pattern": m.get("pattern"), "dismissed": m.get("count", 3)}
    return None

IMP_RANK = {k: i for i, k in enumerate(IMPACTS + (NIT,))}  # a verifier may lower a Low to a Nit (SC-79)

# A scripted FAIL's impact by rule (it used to be High for every rule). A live credential is Critical; code that runs
# input, or a page that throws, is High; an accessibility or layout failure is Medium unless it locks people out.
SCAN_IMPACT = {"eval": "High", "py-eval": "High", "console-error": "High", "click-error": "High", "not-focusable": "High",
               "no-focus-style": "Medium", "focus-obscured": "Medium", "zoom-off": "Medium", "html-nested-interactive": "Medium", "sideways": "Medium",
               "test-const-assert": "Medium", "test-duplicate-name": "Medium",
               "ci-pwn-request": "Critical", "ci-if-always-true": "Medium", "agent-literal-credential": "Critical"}  # a test that can't fail hides bugs; it isn't one itself
def scan_impact(rule):
    try:
        import scan_secrets
        secret = {rid for rid, sev, *_ in scan_secrets.PROVIDERS if sev == "FAIL"} | {"private-key", "db-url-password"}
    except Exception: secret = set()
    base = rule[len("secret-"):] if rule.startswith("secret-") else rule  # the secret scan reports its rules as secret-<id>
    return "Critical" if rule.startswith("secret-") and base in secret else SCAN_IMPACT.get(rule, "High")

def scan_rows(path):
    try: rep = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception as e: die(f"can't read scan report {path}: {e}")
    out = []
    for r in rep.get("findings", []):
        if r.get("sev") != "FAIL": continue
        m = re.match(r"(.+?):(\d+)$", r.get("where", ""))
        out.append({"category": r["rule"], "impact": scan_impact(r["rule"]), "file": m.group(1) if m else r.get("where", ""), "line": int(m.group(2)) if m else 0,
                    "quote": "", "title": r["what"], "evidence": f"scripted row {r.get('id')} ({r.get('rule')})", "failing_case": r.get("evidence") or r["what"],
                    "verified": "executed" if r.get("level") == "runtime" else "traced", "remediation": "", "source": "scan", "scan_id": r.get("id")})
    return out

def split_same_reviewer(mem, outside_ri=None):
    """A cluster holding two findings from one reviewer (or two scanner rows) is two issues joined through a third
    finding (A1~B and A2~B), never one: split it. A reviewer's repeated finding (same id: file, category and quote) is
    one finding, not two. Each of the busiest reviewer's findings seeds a group; every other member joins the group it
    is most like (a member similar() to it first, then the same file and the closest line) among those with nothing yet
    from its reviewer. Outside rows only add a vote (they can't merge or split our findings): they never seed a group,
    and join the group they are most like. mem is a list of (raw id, reviewer index or None for the scan, finding)."""
    key = lambda ri: "scan" if ri is None else ri
    outs = set(outside_ri) if isinstance(outside_ri, (set, tuple, list)) else {outside_ri}  # the outside reviewer and voided reviews: neither seeds nor splits a group
    ours = lambda x: outside_ri is None or x[1] not in outs
    seen, kinds = set(), {}
    for x in mem:
        if ours(x):
            k = (key(x[1]), x[2].get("id"))
            if k not in seen: seen.add(k); kinds[key(x[1])] = kinds.get(key(x[1]), 0) + 1
    if all(v == 1 for v in kinds.values()): return [mem]
    most = max(kinds, key=lambda k: (kinds[k], str(k)))
    groups, first = [], {}
    for x in mem:
        if ours(x) and key(x[1]) == most:
            fid = x[2].get("id")
            if fid in first: first[fid].append(x)  # the same finding written twice: one group
            else: first[fid] = [x]; groups.append(first[fid])
    def fit(x, g):
        return (0 if any(similar(x[2], y[2]) for y in g) else 1,
                min((0 if y[2]["file"] == x[2]["file"] else 1, abs(int(y[2].get("line") or 0) - int(x[2].get("line") or 0))) for y in g))
    for x in sorted((x for x in mem if not (ours(x) and key(x[1]) == most)), key=lambda x: (str(x[2]["file"]), int(x[2].get("line") or 0))):
        same_id = [g for g in groups if any(ours(y) and key(y[1]) == key(x[1]) and y[2].get("id") == x[2].get("id") for y in g)] if ours(x) else []
        if same_id: same_id[0].append(x); continue  # this reviewer's repeat of a finding already placed
        free = groups if not ours(x) else [g for g in groups if key(x[1]) not in {key(y[1]) for y in g if ours(y)}]
        best_ = min(free, key=lambda g: fit(x, g)) if free else None
        if best_ is not None and (fit(x, best_)[0] == 0 or not ours(x) or x[1] is None): best_.append(x)  # outside rows and scan rows go to the nearest group
        else: groups.append([x])  # like none of the groups it may join: its own finding, never folded into another (§5.56 round 3)
    return groups

def matched_votes(rows):
    """The most reviewers joined by similar() alone among one group's members: the agreement the script itself saw,
    without the dedup agent's groups (an agreed Low skips verification only on this, §5.56)."""
    par = list(range(len(rows)))
    def f_(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if rows[i][0] != rows[j][0] and similar(rows[i][1], rows[j][1]): par[f_(i)] = f_(j)
    comp = {}
    for i, (ri, _) in enumerate(rows): comp.setdefault(f_(i), set()).add(ri)
    return max((len(v) for v in comp.values()), default=0)

def tally(paths):
    scan = groups = None
    if "--groups" in paths:
        i = paths.index("--groups"); gp = paths[i + 1] if i + 1 < len(paths) else die("--groups needs a file"); paths = paths[:i] + paths[i + 2:]
        try: groups = json.loads(pathlib.Path(gp).read_text(encoding="utf-8")).get("groups", [])
        except Exception as e: die(f"can't read groups {gp}: {e}")
    outside = None
    if "--outside" in paths:
        i = paths.index("--outside"); outside = paths[i + 1] if i + 1 < len(paths) else die("--outside needs a file"); paths = paths[:i] + paths[i + 2:]
    if "--scan" in paths:
        i = paths.index("--scan"); scan = paths[i + 1] if i + 1 < len(paths) else die("--scan needs a report path"); paths = paths[:i] + paths[i + 2:]
    no_scan = "--no-scan" in paths; paths = [x for x in paths if x != "--no-scan"]
    degraded = ["the scripted checks did not run (the tally went on without them)"] if no_scan else []
    if scan:
        try: blocked = json.loads(pathlib.Path(scan).read_text(encoding="utf-8")).get("degraded") or []
        except (OSError, ValueError, AttributeError): blocked = []
        if blocked: degraded.append("these scripted checks could not run: " + ", ".join(map(str, blocked)))  # SKILL.md rule 8: blocked or unavailable checks make the review DEGRADED
    if not paths: die("tally needs the blind review files (for example .critic/reviews/review-*.json); refusing to count scan rows alone")
    if (D / "ledger.json").exists() and not ledger():  # unreadable: the stale-review and stop-record checks below would silently pass (ultimate audit V31)
        die(".critic/ledger.json is unreadable, so this run's start time is unknown and old reviews can't be told from new ones; nothing was counted. Fix it, or run critic_ledger.py init and start again")
    started = ledger().get("started_at")
    if started:  # a review file older than this run is left over from an earlier one: counting it would invent votes
        stale = [p for p in paths if pathlib.Path(p).resolve().parent == (D / "reviews").resolve() and pathlib.Path(p).exists()
                 and pathlib.Path(p).stat().st_mtime < started - 2]
        if stale: die(f"refusing to count {', '.join(stale)}: written before this run started, so it is from an earlier run. Remove it, or have a fresh reviewer write it again")
    snap_f = D / "tally-reviews.json"; snap = {}  # audit P2: the reviews as the first tally of this run counted them
    try: snap = json.loads(snap_f.read_text(encoding="utf-8")) if snap_f.is_file() and not snap_f.is_symlink() else {}
    except (OSError, ValueError): snap = {}
    if not isinstance(snap, dict) or snap.get("started") != started or not isinstance(snap.get("hashes"), dict): snap = {"started": started, "hashes": {}}
    now = {pathlib.Path(p).name: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in paths if pathlib.Path(p).is_file()}
    changed = sorted({k for k, h in now.items() if snap["hashes"].get(k) != h} | (set(snap["hashes"]) - set(now))) if groups is not None and snap["hashes"] else []  # changed, new, or left out since that tally (batch 5 review, round 2)
    if changed: die(f"{', '.join(changed)} changed, appeared or went missing since the tally that listed the dedup candidates, so these groups no longer match the reviews and every verifier would run twice. "
                    "Tally again without --groups and redo the dedup step, or start the round again with critic_ledger.py round")
    if groups is None: snap["hashes"] = now  # the tally that wrote dedup-candidates.json: the grouped tally must count the same reviews
    try: put(snap_f, json.dumps(snap, indent=1))
    except OSError: pass
    reviews = [reviewer_rows(p) for p in paths]
    # One stop record speaks for each review (5.5.0 blind rounds 1 and 2): the newest from an agent whose own Write or
    # Edit made the file, else the newest at all. So a fresh reviewer who rewrote a voided review is judged on its own,
    # and one who never wrote it can neither clear a void nor lend its blindness to the file.
    latest = {}
    for st_ in (D / "stops").glob("*.json") if (D / "stops").is_dir() and not (D / "stops").is_symlink() else []:  # written by the stop hook; agents can't write there
        try:
            j_ = json.loads(st_.read_text(encoding="utf-8"))
            if not isinstance(j_, dict) or (started and float(j_.get("at") or 0) < started - 2): continue
            key_ = (bool(j_.get("wrote", True)), float(j_.get("at") or 0))  # a record from before "wrote" existed counts as a writer's
            old_ = latest.get(j_.get("review"))
            if old_ is None or key_ >= (bool(old_.get("wrote", True)), float(old_.get("at") or 0)): latest[j_.get("review")] = j_
        except (OSError, ValueError, AttributeError, TypeError): pass
    recorded = set(latest)  # 03 §5.56 item 15: reviews whose agent the stop hook saw working in its private copy, and every review it saw at all
    blind = {k for k, v in latest.items() if v.get("workspace")}
    in_reviews = lambda p: pathlib.Path(p).resolve().parent == (D / "reviews").resolve()  # a stop record names a file in .critic/reviews/; any other file (an archived one included) came from no hooked reviewer this run
    unproven = [pathlib.Path(p).name for p in paths if not in_reviews(p) or pathlib.Path(p).name not in blind]
    no_copy = [pathlib.Path(p).name for p in paths if in_reviews(p) and pathlib.Path(p).name in recorded - blind]  # 9 Nov rerun: say which check failed
    no_record = [n for n in unproven if n not in no_copy]
    if no_record: degraded.append(f"blindness not shown for {', '.join(no_record)} (no stop record: the stop hook didn't run for its agent, or its reply didn't name the review file)")
    if no_copy: degraded.append(f"blindness not shown for {', '.join(no_copy)} (its stop record says the agent had no private copy, so it didn't work blind)")
    # The proctor (03 §5.57 item 35): a review whose agent's transcript shows another reviewer's or the scan's work is
    # voided. Its votes don't count; each of its findings that no honest reviewer also found goes to blind verification
    # and is kept only if the verifier reproduces it by running it, labelled, never as a vote and never raising an impact.
    voided, unchecked, unchecked_why, copies = {}, [], {}, {}
    try: sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "hooks")); import proctor as proctor_
    except Exception: proctor_ = None
    for name_, j_ in latest.items():
        pr = j_.get("proctor") if isinstance(j_.get("proctor"), dict) else None
        if pr is None: continue
        saw, again = list(pr.get("saw") or []), {}
        if proctor_ and j_.get("transcript"):  # checked again now, against every mark known by this tally (a review stamped after this reviewer stopped)
            again = proctor_.check(ROOT, j_["transcript"], name_)
            if again.get("checked"): saw = sorted(set(saw) | set(again.get("saw") or [])); pr = dict(pr, checked=True)
            elif again.get("why") in ("the run's marks can't be read", "the copy check couldn't finish in time"): pr = dict(pr, checked=False, why=again["why"])  # unreadable marks now: never "saw nothing" (5.6.0 re-review C5)
        cp = sorted(set(pr.get("copied") or []) | set(again.get("copied") or []))
        if cp: copies[str(name_)] = cp[:4]  # flagged, never voided (03 §5.57 item 40; 5.8.0 measurement)
        if saw: voided[name_] = [str(x)[:120] for x in saw][:6]
        elif not pr.get("checked"): unchecked.append(str(name_)); unchecked_why[str(name_)] = str(pr.get("why") or "no readable transcript")
    # The reviewers' standard (03 §5.57 item 44): a review whose claiming agent broke it is cut, voided as above.
    cut_by, blocked_by = {}, {}
    try: import conduct as conduct_
    except Exception: conduct_ = None
    if conduct_:
        owners = conduct_.claims(ROOT)
        for agent_, why_ in sorted(conduct_.all_listed(ROOT, "cut").items()):
            if not why_: continue
            if owners.get(agent_): cut_by[owners[agent_]] = why_
            else: degraded.append(f"an agent that had claimed no review broke the reviewers' standard ({why_[0][:160]}), so no review is cut for it")  # 5.9.0 blind round C7: it can't be tied to a review file
        for agent_, why_ in sorted(conduct_.all_listed(ROOT, "blocked").items()):
            if why_: blocked_by[owners.get(agent_) or (f"verifier {agent_[:8]}" if str(why_[0]).startswith("(verifier) ") else f"agent {agent_[:8]} (no claim)")] = [len(why_)] + [str(w).removeprefix("(verifier) ")[:140] for w in why_[:2]]  # a verifier's blocks too (03 §5.57 item 70)
        loose = conduct_.listed(ROOT, "unattributed", "unattributed")
        if loose: degraded.append(f"the project or Curmudgeon's records changed while reviewers or verifiers ran, and no single agent's command covers the change, so no review is cut for it ({len(loose)}: " + "; ".join(w[:140] for w in loose[:3]) + ")")  # the outcome check (03 §5.57 item 52)
    for name_, why_ in cut_by.items(): voided.setdefault(name_, [])
    voided_paths = [p for p in paths if in_reviews(p) and pathlib.Path(p).name in voided]
    paths = [p for p in paths if p not in voided_paths]
    reviews = [reviewer_rows(p) for p in paths]
    for p in voided_paths:
        nm_ = pathlib.Path(p).name; parts_ = []
        if voided.get(nm_): parts_.append(f"its agent's transcript shows {'; '.join(voided[nm_])}")
        if cut_by.get(nm_): parts_.append(f"its agent broke the reviewers' standard: {'; '.join(w[:160] for w in cut_by[nm_][:3])}")
        degraded.append(f"review {'cut' if cut_by.get(nm_) and not voided.get(nm_) else 'voided by the proctor'}: {nm_} ({'; and '.join(parts_)}); its votes don't count, and its findings no honest reviewer raised are kept only if a verifier reproduces them")
    if voided_paths and not paths: degraded.append("every reviewer was voided by the proctor, so no finding has a vote")
    L_ = ledger(); tier_ = L_.get("tier") or "full"; want_ = {"trivial": "A", "lite": "A"}.get(tier_, "ABC")  # critic_run.py's REVIEWERS
    have_ = {pathlib.Path(p).name for p in paths + voided_paths}
    lost_ = [f"review-{x}.json" for x in want_ if f"review-{x}.json" not in have_]
    if lost_ and L_.get("started_at") and any(re.fullmatch(r"review-[A-Z]\.json", n) for n in have_):  # a reviewer that stopped before writing (a usage limit, a crash) is named, never just a smaller vote (SC-84)
        degraded.append(f"the {tier_} tier runs {len(want_)} reviewer(s), but {', '.join(lost_)} {'was' if len(lost_) == 1 else 'were'} not in this tally (its reviewer never wrote it, or it was left out), so fewer reviewers voted")
    unchecked = sorted({x for x in unchecked if x in {pathlib.Path(p).name for p in paths}})
    flagged = [f"possible copy: {name_}'s own words hold {', '.join(cp)} (flagged for the owner to judge; its votes still count)"  # a flag, never DEGRADED (03 §5.57 item 53: two honest reviews of a small file share 48 characters); a voided review's line already says its votes don't count (5.8.0 blind round C4)
               for name_, cp in sorted((k, v) for k, v in copies.items() if k not in voided and k in {pathlib.Path(p).name for p in paths})]  # only reviews in this tally (5.9.2 lite review)
    if unchecked: degraded.append("the proctor couldn't check " + ", ".join(f"{x} ({unchecked_why.get(x, 'no readable transcript')})" for x in unchecked) + ", so whether its agent saw another's work is unknown")
    coverage = {"read": set(), "not_reached": set()}  # files the reviewers say they read, and the ones they didn't reach (SC-46)
    sandbox = []  # sandbox scenario lines: numbered SB1, SB2 ... here, so the teardown's SANDBOX LEDGER has a source (SC: self-review D C6)
    set_aside = []  # candidates a reviewer dropped, with the guard it relied on: logged so the eval can measure self-filtering, never counted
    for p in paths:
        try: v = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
        except (ValueError, OSError): continue
        cov = v.get("coverage") if isinstance(v, dict) else None
        if isinstance(cov, dict):
            for k_ in ("read", "not_reached"):
                if isinstance(cov.get(k_), list): coverage[k_] |= {norm_path(str(x)) for x in cov[k_] if isinstance(x, str)}
        aside = v.get("set_aside") if isinstance(v, dict) else None
        if isinstance(aside, list):  # anything else (null, a number) is ignored: the list is only a log
            set_aside += [dict(scrub(x), reviewer=pathlib.Path(p).stem) for x in aside if isinstance(x, dict)]
        sb = v.get("sandbox") if isinstance(v, dict) else None
        if isinstance(sb, list):
            for x in sb[:40]:
                if not isinstance(x, dict) or not str(x.get("scenario") or "").strip(): continue
                x = {k: redact_finding_text(str(x.get(k) or "")) for k in ("scenario", "happens", "result", "how")}  # a key typed into a scenario is masked like any finding text
                sandbox.append({"id": f"SB{len(sandbox) + 1}", "reviewer": pathlib.Path(p).stem[-1:], "scenario": str(x.get("scenario"))[:200],
                                "happens": str(x.get("happens") or "")[:300], "result": str(x.get("result") or "")[:120],
                                "how": "driven" if str(x.get("how") or "").lower() == "driven" else "traced"})
    n = len(reviews); need = 1 if n <= 1 else math.ceil(2 * n / 3)  # no honest reviewer left (all voided): a vote is still one vote, never zero
    # an outside run we can't see never counts as executed: verification decides
    outside_rows = [dict(r, source="outside", verified=r.get("verified") if r.get("verified") == "inferred" else "traced") for r in reviewer_rows(outside)] if outside else []
    voided_rows = [[dict(r, source="voided", voided_from=pathlib.Path(p).name, verified=r.get("verified") if r.get("verified") == "inferred" else "traced") for r in reviewer_rows(p)] for p in voided_paths]  # one channel each; a voided agent's own run claims nothing
    L = ledger(); out = {"tier": L.get("tier") or "full", "degraded": degraded, "flagged": flagged, "reviewers": n, "votes_needed": need, "outside": None, "kept": [], "contested": [], "dropped": [], "retracted": [], "rejected": [], "parts_rejected": [], "suppressed": [], "ruling_committed": [], "set_aside": set_aside, "sandbox": sandbox, "nits": [], "coverage": coverage_report(coverage), "blocked": blocked_by}
    scanned = scan_rows(scan) if scan else []
    accepted = []  # (raw_id, reviewer_index or None for scan, finding)
    OUTSIDE_RI = len(reviews) + 1; VOIDED = set(range(len(reviews) + 2, len(reviews) + 2 + len(voided_rows))); ASIDE = {OUTSIDE_RI} | VOIDED  # channels that never vote as one of ours
    for ri, rows in list(enumerate(reviews)) + ([(len(reviews), scanned)] if scanned else []) + ([(OUTSIDE_RI, outside_rows)] if outside else []) + [(len(reviews) + 2 + k, vr) for k, vr in enumerate(voided_rows)]:
        is_scan = bool(scanned) and ri == len(reviews)
        for k, f in enumerate(rows):
            for k_ in ("impact", "category", "title", "file", "evidence", "failing_case", "verified", "remediation", "quote"):
                if f.get(k_) is not None and not isinstance(f[k_], str): f[k_] = json.dumps(f[k_], ensure_ascii=False)  # a pasted or malformed value never crashes a later step
            if f.get("quote") is None: f["quote"] = ""  # "quote": null is no quote, not a crash
            if f.get("_reject"):  # a broken parts list (03 §5.57 item 64): named apart, with the finding it belongs to, which stands (5.10.3 blind round, F-a2ebf72a)
                out["parts_rejected"].append({"review": ri + 1 if ri < len(reviews) else None, "finding_title": str(f.get("title") or "")[:120], "why": f.pop("_reject")}); continue
            f["impact"] = str(f.get("impact", "")).title(); f["file"] = norm_path(f.get("file"))
            if not inside_root(f["file"]):
                out["rejected"].append({"finding": f, "why": ["names a file outside the project: never read, never sent to a verifier"]}); continue
            try: f["line"] = int(re.match(r"\s*(\d+)", str(f.get("line") or "0")).group(1))
            except AttributeError: f["line"] = 0
            f["id"] = fingerprint(f); f["raw"] = "x" + hashlib.sha1(f"{ri}|{k}|{f['id']}".encode()).hexdigest()[:7]  # opaque: the dedup agent can't tell reviewers apart
            errs = validate(f)
            if errs: out["rejected"].append({"finding": f, "why": errs}); continue
            if f["verified"] == "executed" and not f.get("quote") and not is_scan:
                f["verified"] = "traced"  # an 'executed' claim needs a quote the script can check; without one it counts as traced
            q = quote_check(f, ROOT)
            if q is False and ri == OUTSIDE_RI:  # another model's viewer may number lines differently: a long quote found on exactly one line is moved there
                moved = relocate_quote(f, ROOT)
                if moved: f["line_cited"], f["line"] = f["line"], moved; f["id"] = fingerprint(f); q = True
            if q is False:  # retracted all the same; the tally only notes when the exact quote is elsewhere in that file (a wrong line number, often from cat -n over several files)
                elsewhere = relocate_quote(f, ROOT) if ri != OUTSIDE_RI else None
                out["retracted"].append({"finding": f, "why": "quoted code is not at the cited file:line" + (f" (the exact quote is at line {elsewhere}: a wrong line number, still retracted)" if elsewhere else "")}); continue
            f["quote_checked"] = q is True
            req = f.get("requirement") if isinstance(f.get("requirement"), dict) else None
            if req and req.get("basis") == "stated" and not _cites_real_line(req.get("where"), ROOT):
                req["basis"] = "inferred"; req["why"] = f"cited {req.get('where')}, which is not a real line"; f["requirement"] = req
            if req and req.get("basis") == "inferred" and f["impact"] in ("Critical", "High"):  # SC-55: inferred is not stated
                f["impact_capped_from"] = f["impact"]; f["impact"] = "Medium"
            s_ = suppressed_by_ledger(f, L)
            if s_ and ledger_committed():  # a ledger the repository ships could be anyone's: its rulings are shown, never applied
                out["ruling_committed"].append({"finding": f, "why": s_}); s_ = None
            if s_: out["suppressed"].append({"finding": f, "why": s_}); continue
            rl = ruling_like(f, L) if not ledger_committed() else None
            if rl: f["ruling_like"] = rl
            if f["impact"] == NIT:  # SC-79: listed under Nits, never counted, never voted on, never verified
                if not any(similar(f, x) for x in out["nits"]): out["nits"].append(f)
                continue
            note = memory_note(f, L) if not ledger_committed() else None  # a ledger the repository ships could be anyone's: its memories note nothing either (5.6.0 re-review C7)
            if note: f["memory_note"] = note
            accepted.append((f["raw"], None if is_scan else ri, f))
    out_raised = sum(1 for _, ri, _ in accepted if ri == OUTSIDE_RI)
    parent = {r: r for r, _, _ in accepted}
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b):
        if a in parent and b in parent: parent[find(a)] = find(b)
    for i in range(len(accepted)):
        for j in range(i + 1, len(accepted)):
            ra, ia, a = accepted[i]; rb, ib, b = accepted[j]
            if ia == ib and ia != OUTSIDE_RI and a.get("id") == b.get("id"): union(ra, rb); continue  # a voided review's own repeat too (5.5.0 blind round 2)  # one source's repeat of one finding (same file, category and quote) is one finding, never two votes or two packets (§5.56 round 3)
            if ia in VOIDED and ib in VOIDED and ia != ib:  # two voided reviews' same finding is one finding (5.5.0 blind round: it was listed twice)
                if similar(a, b): union(ra, rb)
                continue
            if ia == ib or ia in ASIDE or ib in ASIDE: continue  # outside findings are attached below, one cluster each: they never join two of ours  # never merge two findings from the same reviewer (or two scanner rows: two keys on one line are two leaks)
            if similar(a, b): union(ra, rb)
    is_doc = {r: bool(re.search(r"\.(md|mdx|markdown|rst|txt|adoc)$|(^|/)(readme|changelog|license|contributing)$", f["file"] or "", re.I)) for r, _, f in accepted}  # by file type, never by a name inside a code path
    outside_raw = {r for r, ri, _ in accepted if ri in ASIDE}
    for g in groups or []:
        g = [x for x in g if x in parent and x not in outside_raw]
        for kind in (True, False):  # a false claim in the docs and the code that makes it false are fixed in different places: never merged
            part = [x for x in g if is_doc[x] == kind]
            for x in part[1:]: union(part[0], x)
    # Attach each outside finding to at most ONE of our clusters (similar wording, or grouped with it by the dedup
    # agent), the nearest by file and line. It adds a vote there and nothing else: it can't merge two of our findings,
    # and it never sets the impact (see below).
    ours = [(r, f) for r, ri, f in accepted if ri not in ASIDE]
    grouped = {}
    for g in groups or []:
        for x in g: grouped.setdefault(x, set()).update(g)
    for r, ri, f in accepted:
        if ri not in ASIDE: continue
        fq = dict(f, quote=f.get("quote") if len(norm_code(f.get("quote"))) >= 12 else "")  # a one-letter quote matches anything: never enough to attach
        cands = [(0 if o["file"] == f["file"] else 1, abs(int(o.get("line") or 0) - int(f.get("line") or 0)), ro) for ro, o in ours
                 if similar(fq, dict(o, quote=o.get("quote") if len(norm_code(o.get("quote"))) >= 12 else "")) or ro in grouped.get(r, ()) and is_doc[ro] == is_doc[r]]
        if cands: parent[r] = find(min(cands)[2])
    # The dedup agent gets every finding not already merged, listed by file (pairs by line distance missed real
    # duplicates cited at distant lines or in another file). No reviewer names or votes; ids are opaque.
    by_root = {}
    for r, ri, f in accepted: by_root.setdefault(find(r), []).append((r, ri, f))
    parts = [p_ for mem in by_root.values() for p_ in split_same_reviewer(mem, ASIDE)]  # §5.56: grouping is transitive; one reviewer's two findings stay two
    by_file = {}
    for mem in parts:
        r, _, f = mem[0]
        by_file.setdefault(f["file"] or "(no file)", []).append({"id": r, "also": [x for x, _, _ in mem[1:]], "line": f["line"], "title": f["title"], "quote": f.get("quote", "")[:200]})
    cands = sum(len(v) for v in by_file.values()) if len(parts) > 1 else 0
    # One source's findings are never merged with each other (split_same_reviewer, §5.56), so when every finding left came
    # from one source (a single reviewer, with no scanner row and no outside answer) no grouping can change the count:
    # the dedup agent has nothing to do and isn't started (03 §5.57 item 89).
    can_merge = cands > 0 and len({ri for mem in parts for _, ri, _ in mem}) > 1
    out["dedup_can_merge"] = can_merge
    (D).mkdir(parents=True, exist_ok=True)
    from critic_findings import proctor_mark  # the proctor (03 §5.57 item 35): a reviewer's tool output showing one of these marks read the file
    dmk = proctor_mark(ROOT, "the dedup candidates")
    put((D / "dedup-candidates.json"), json.dumps({"mark": dmk, "instructions": "Group findings that describe the same underlying issue (same cause, one fix resolves both), within a file or across files. Return {\"groups\": [[id, ...], ...]} listing only merged sets; use the 'id' values.", "findings_by_file": scrub(by_file), "mark_end": dmk}, indent=1, ensure_ascii=False))
    clusters = []
    for mem in parts:
        c = {"members": [], "reviewers": set(), "scan": False, "outside": False, "voided": False}
        for r, ri, f in mem:
            c["members"].append(f)
            if ri is None: c["scan"] = True
            elif ri == OUTSIDE_RI: c["outside"] = True
            elif ri in VOIDED: c["voided"] = True
            else: c["reviewers"].add(ri)
        c["members"] = [x for x in c["members"] if x.get("source") != "voided"] or c["members"]  # a voided review never sets the wording or impact of a finding an honest reviewer raised
        c["votes_matched"] = matched_votes([(ri, f) for _, ri, f in mem if ri is not None and ri not in ASIDE])  # reviewers the script itself matched within this group, without the dedup agent
        by_file = {}
        for _r, ri, f in mem:
            if ri is not None and ri not in ASIDE: by_file.setdefault(norm_path(f.get("file")), set()).add(ri)
        if len(c["reviewers"]) > 1 and not any(len(v) > 1 for v in by_file.values()):  # audit V32: a dedup group across files with no file two reviewers share
            c["cross_file"] = True  # merged for the report, but its votes are the ones the script matched itself, so two unrelated findings never make one kept finding
        clusters.append(c)
    of = n + (1 if outside else 0)
    if outside:
        out["outside"] = {"file": str(outside), "raised": len(outside_rows), "accepted": out_raised,
                          "lines_corrected": sum(1 for _, ri, f in accepted if ri == OUTSIDE_RI and f.get("line_cited")),
                          "matched_ours": sum(1 for c in clusters if c["outside"] and (c["reviewers"] or c["scan"])),
                          "only_outside": sum(1 for c in clusters if c["outside"] and not c["reviewers"] and not c["scan"])}
    for c in clusters:
        m = c["members"]; votes = (max(c["votes_matched"], 1) if c.get("cross_file") else len(c["reviewers"])) + (1 if c["outside"] else 0)
        if c["voided"] and not c["reviewers"] and not c["scan"] and not c["outside"]:  # only a voided review raised it: verified blind, kept only if reproduced
            best = sorted(m, key=lambda x: IMP_RANK[x["impact"]])[0]
            out["contested"].append(dict(best, votes=0, of=of, voided_only=True, scan_confirmed=False, locations=[f"{best['file']}:{best.get('line', '')}"], raised_by=["voided review"])); continue
        if c["outside"] and not c["reviewers"] and not c["scan"]:  # only the outside reviewer saw it: always verified blind
            best = sorted(m, key=lambda x: IMP_RANK[x["impact"]])[0]
            out["contested"].append(dict(best, votes=1, of=of, outside_only=True, scan_confirmed=False, locations=[f"{best['file']}:{best.get('line', '')}"], raised_by=["outside"])); continue
        if votes == 0 and c.get("scan"):  # found only by the detector: kept on its evidence, verified like any other
            f = dict(m[0], votes=0, of=of, locations=[f"{m[0]['file']}:{m[0].get('line', '')}"], raised_by=["scan"], scan_confirmed=True, **({"measured": True} if m[0].get("verified") == "executed" and MEASURED.match(str(m[0].get("category"))) else {}))
            out["kept"].append(f); continue
        # impact, wording and evidence come from our own reviewers (or the scan); an outside finding only adds its vote
        human = [x for x in m if x.get("source") not in ("scan", "outside")] or [x for x in m if x.get("source") != "outside"] or m
        best = sorted(human, key=lambda x: (["executed", "traced", "inferred"].index(x["verified"]), IMP_RANK[x["impact"]]))[0]
        theirs = [x["impact"] for x in m if x.get("source") == "outside"]
        rated = sorted({x["impact"] for x in human + [y for y in m if y.get("source") == "scan"] if x["impact"] in IMP_RANK and x["impact"] != NIT}, key=lambda k: IMP_RANK[k])  # the scan's rule is a rating too: a scripted High that reviewers call Low is a disagreement
        f = dict(best, votes=votes, votes_ours=len(c["reviewers"]), votes_matched=c["votes_matched"], of=of, impact=rated[0] if rated else "Low", scan_confirmed=bool(c.get("scan")),
                 locations=sorted({f"{x['file']}:{x.get('line', '')}" for x in m}), raised_by=sorted({x["source"] for x in m}))
        if any(x.get("security") is True for x in m) or f.get("security") is True: f["security"] = True  # one reviewer's flag is the cluster's: it only ever adds the security rules (collected round review)
        if any(x.get("source") == "scan" and x.get("verified") == "executed" and MEASURED.match(str(x.get("category"))) for x in m): f["measured"] = True  # a scripted runtime measurement is in this cluster
        if len(rated) > 1: f["impact_split"] = rated  # §5.56: reviewers disagreed on the impact; it is filed at the highest and always verified, and the verifier may lower it
        else: f.pop("impact_split", None)
        if theirs: f["outside_impact"] = theirs[0]  # shown, never used: the outside reviewer's own rating
        if c.get("scan") and best.get("source") != "scan":  # a reviewer restated a scripted row: keep the script's evidence too
            f["scan_evidence"] = [x["evidence"] for x in m if x.get("source") == "scan"]
        mn = next((x["memory_note"] for x in m if x.get("memory_note")), None)
        if mn and f["impact"] in ("Medium", "Low"): f["memory_note"] = mn
        else: f.pop("memory_note", None)
        executed = any(x["verified"] == "executed" for x in m) or bool(c.get("scan"))
        unanchored = not any(x.get("quote_checked") for x in m if x.get("source") != "outside") and not c.get("scan")
        if unanchored and not executed and len(c["reviewers"]) < 2 and f["impact"] in ("Critical", "High", "Medium"):
            if f["impact"] == "Medium" and n > 1: f["single_vote"] = True  # 03 §5.57.6 holds without a quote too (batch 1 review round 2)
            out["contested"].append(f)  # an outside vote never stands in for a check  # nothing the script could check: verify it, even on one reviewer
        elif (votes >= need and not (out["tier"] == "trivial" and n == 1 and f["impact"] in ("Critical", "High"))) or executed: out["kept"].append(f)  # audit V07: in the trivial tier one reviewer's traced Critical or High is contested, as the docs say, never kept unverified
        elif f["impact"] in ("Critical", "High"): out["contested"].append(f)
        elif (f["impact"] == "Medium" or f["impact"] == "Low" and not unanchored) and n > 1 or c.get("cross_file"):  # 03 §5.57 item 61: a quoted Low one of several reviewers raised is verified too, not dropped (the milestones lost planted bugs this way); kept only if confirmed, as a Medium  # 03 §5.57.6: one reviewer's Medium goes to a blind verifier and is kept only if confirmed (the self-review lost a real High this way); so does a cross-file group whatever its impact (batch 5 review: two reviewers' Lows were dropped unverified)
            f["single_vote"] = True; out["contested"].append(f)
        else: out["dropped"].append({"finding": f, "why": f"raised by {votes} of {n} reviewers, not executed"})
    vd = D / "verify"; vd.mkdir(parents=True, exist_ok=True)
    for old in vd.glob("*.json"): old.unlink()
    pk_mark = proctor_mark(ROOT, "the verification packets")
    for f in out["kept"] + out["contested"]:
        if f["impact"] == "Low" and not f.get("impact_split") and f.get("votes_matched", 0) >= need and not f.get("outside_only") and not f.get("voided_only"): continue  # agreed Lows skip verification: only when every reviewer said Low and the script itself matched enough of them (a dedup group or an outside vote alone never skips it, §5.56)
        if f.get("raised_by") == ["scan"] and f.get("verified") == "executed" and MEASURED.match(str(f.get("category"))): continue  # a measurement, not an interpretation: nothing to reproduce
        packet = dict({"mark": pk_mark} if pk_mark else {}, **{k: f.get(k) for k in ("id", "category", "impact", "file", "line", "quote", "title", "failing_case", "preconditions", "root_cause") if k in f})
        if pk_mark: packet["mark_end"] = pk_mark
        if f.get("voided_only"): packet["needs_a_run"] = "This finding is kept only if you reproduce it by running it (reproduced: executed); a trace alone won't keep it."  # 5.5.0 blind round
        if is_security(f): packet["security"] = True  # the verifier is told the security rules apply (collected round review)
        put((vd / f"{f['id']}.json"), json.dumps(scrub(packet), indent=1, ensure_ascii=False))
    tmk = proctor_mark(ROOT, "the tally")
    out = dict({"mark": tmk}, **{k: v for k, v in out.items() if k != "mark"}, mark_end=tmk)  # first and last key: a partial read from either end shows it
    put((D / "tally.json"), json.dumps(scrub(out), indent=1, ensure_ascii=False))
    if MEMORY_HITS and (D / "ledger.json").exists():  # keep memories that are in use from retiring
        led = pathlib.Path(__file__).resolve().parent / "critic_ledger.py"
        for n_ in sorted(set(MEMORY_HITS)): subprocess.run([sys.executable, str(led), "memories", "--hit", str(n_)], cwd=ROOT, env=dict(os.environ, CRITIC_ROOT=str(ROOT)), capture_output=True)
    print(f"{n} review(s), {sum(len(r) for r in reviews)} raw findings → kept {len(out['kept'])}, contested {len(out['contested'])}, "
          f"dropped {len(out['dropped'])}, retracted {len(out['retracted'])}, rejected {len(out['rejected'])}, hidden by your rulings {len(out['suppressed'])}, "
          f"noted as like past dismissals {sum(1 for f in out['kept'] + out['contested'] if f.get('memory_note'))}")
    print(f"verification packets: {len(list(vd.glob('*.json')))} in {vd.relative_to(ROOT)}")
    if out["outside"]: print("outside reviewer: {raised} raised, {accepted} passed the contract and quote checks ({lines_corrected} at a corrected line), {matched_ours} matched ours, {only_outside} only theirs (all sent to verification)".format(**out["outside"]))
    if groups is None and can_merge: print(f"dedup: {cands} finding(s) listed in .critic/dedup-candidates.json; have a dedup agent group them, then rerun tally with --groups")
    return 0

VERIFIER_LOG = []
def write_verifier_log():
    """Every refutation and downgrade is kept in .critic/refutations.jsonl, so a verifier that talks the review out of
    real bugs can be caught: the spot-check (critic_ledger.py spotcheck) and the eval kit sample these."""
    if not VERIFIER_LOG: return
    try: run_no = json.loads((D / "ledger.json").read_text(encoding="utf-8")).get("run", 0)
    except Exception: run_no = 0
    seen = set()
    try: old = (D / "refutations.jsonl").read_text(encoding="utf-8", errors="replace").splitlines() if (D / "refutations.jsonl").exists() else []
    except OSError: old = []
    for line in old:
        try: x = json.loads(line); seen.add((x.get("run"), x.get("id"), x.get("kind")))
        except (ValueError, AttributeError, TypeError): continue  # a damaged line never stops apply
    for kind, f, why, rep in VERIFIER_LOG:
        if (run_no, f.get("id"), kind) in seen: continue  # apply run twice on the same verdicts logs each drop once
        append_line(D / "refutations.jsonl", json.dumps(scrub({"run": run_no, "at": time.strftime("%Y-%m-%d %H:%M"), "kind": kind, "id": f.get("id"), "impact": f.get("impact"),
                             "file": f.get("file"), "line": f.get("line"), "title": f.get("title"), "failing_case": f.get("failing_case"),
                             "why": redact_finding_text(why), "reproduced": rep, "votes": f.get("votes"), "of": f.get("of")}), ensure_ascii=False) + "\n")

def revision_stamp(final):
    """What these findings were reviewed against (SC-38): the git commit, whether the working tree had uncommitted
    changes, and a sha256 of the cited files' contents."""
    def git(*a):
        try: return safegit.run([*a], cwd=ROOT, capture_output=True, text=True, timeout=10, encoding="utf-8", errors="replace").stdout.strip()
        except (OSError, subprocess.TimeoutExpired): return ""
    h = hashlib.sha256(); n = 0
    for f in sorted({str(x.get("file") or "") for x in final}):
        p = ROOT / f
        if f and inside_root(f) and p.is_file(): h.update(f.encode() + b"\0" + p.read_bytes() + b"\0"); n += 1
    return {"sha": git("rev-parse", "--short=12", "HEAD") or None, "dirty": bool(git("status", "--porcelain", "--", ".", ":(exclude).critic")), "payload_sha256": h.hexdigest() if n else None,
            "at": time.strftime("%Y-%m-%d %H:%M:%S")}

def mark_origin(final):
    """In a review of a change (critic_map.py from a git diff), mark each finding introduced or pre-existing (SC-43),
    by script: introduced when its line, or any file:line its evidence, failing case or locations cite, falls in a
    changed hunk, or its file is new. A new caller reaching an old sink therefore counts as introduced. Both kinds are
    counted; pre-existing ones get their own section."""
    try: cm = json.loads((D / "change-map.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return
    if cm.get("mode") != "diff": return
    hk, new = cm.get("hunks") or {}, set(cm.get("new_files") or [])
    gone = set(cm.get("deleted") or [])
    broke = {}  # caller file -> the deleted files and symbols it used (from the blast radius)
    for k, users in (cm.get("radius") or {}).items():
        dfile, _, sym = k.partition(": ")
        if dfile in gone:
            for u in users: broke.setdefault(u, set()).update({sym, dfile})  # the symbol or the full path, never a bare stem like "db" (collected round review)
    def touched(file, line):
        return file in new or any(a <= line < a + max(c, 1) for a, c in hk.get(file, []))
    for f in final:
        locs = [(str(f.get("file") or ""), safe_line(f.get("line")))]
        for text in (f.get("evidence"), f.get("failing_case"), " ".join(f.get("locations") or [])):
            locs += [(m.group(1), int(m.group(2))) for m in re.finditer(r"([\w./-]+\.\w+):(\d+)", str(text or ""))]
        words = " ".join(str(f.get(k) or "") for k in ("title", "evidence", "failing_case"))
        by_deletion = any(fl in broke and any(re.search(rf"(?<![\w$]){re.escape(w)}(?![\w$])", words) for w in broke[fl] if w) for fl, _ in locs)  # a caller the deletion broke, naming what was deleted (Qodo on #17)
        f["origin"] = "introduced" if by_deletion or any(touched(fl, ln) for fl, ln in locs if fl) else "pre-existing"

def safe_line(v):
    try: return int(v or 0)
    except (TypeError, ValueError): return 0

def fix_status(f):
    """Whether a finding's remediation can be offered as a fix: usable, partial (it says so), or not offerable (empty,
    the same as the quoted code, or with unbalanced brackets or quotes in its code)."""
    rem = str(f.get("remediation") or "").strip()
    if not rem: return "none"
    code = re.findall(r"`([^`]+)`", rem) or ([rem] if re.search(r"[(){}\[\];=]", rem) else [])
    if any(norm_code(c) and norm_code(c) == norm_code(f.get("quote")) for c in code) or norm_code(rem) == norm_code(f.get("quote")): return "not offerable: the fix is the same as the code"
    for c in code:
        if any(c.count(a) != c.count(b) for a, b in ("()", "[]", "{}")) or c.count('"') % 2 or c.count("'") % 2 and not re.search(r"\w'\w", c):
            return "not offerable: unbalanced brackets or quotes"
    return "partial" if re.search(r"(?i)\bpartial(ly)?\b|\bonly part\b|\bstop-?gap\b|\bworkaround\b", rem) else "usable"

def boundary_line():
    """What kept reviewers out of .critic/ this run (the sandbox switch): the probe's record, if this run has one."""
    import critic_findings as cf_
    mode = cf_.boundary_mode(ROOT)
    if mode == "off": return "Boundary: not checked (the owner switched the check off)."
    try:
        b = json.loads((D / "boundary.json").read_text(encoding="utf-8")) if (D / "boundary.json").is_file() and not (D / "boundary.json").is_symlink() else None
        started = ledger().get("started_at") or 0
        if b and float(b.get("at") or 0) < started - 2: b = None
    except (OSError, ValueError, TypeError): b = None
    if not b or b.get("result") not in ("os-enforced", "tripwire-only"): return "Boundary: not checked this run (critic_run.py probe wasn't run); say so under Not checked."
    return f"Boundary: {b['result']} ({str(b.get('why') or '')[:160]})."

def verdict_rank(v):
    """Which of two verdicts on one finding applies: the one the verifier ran beats one it traced, which beats one it
    could only infer (a verifier whose tools were denied returns unclear and no run); on equal evidence, the one that
    keeps the finding (confirmed, then downgrade, then unclear, then refuted). The refutation rules still apply after."""
    ev = {"executed": 0, "traced": 1}.get(str(v.get("reproduced") or "").lower(), 2)
    return (ev, {"confirmed": 0, "downgrade": 1, "unclear": 2, "refuted": 3}.get(str(v.get("verdict") or "unclear").lower(), 2))

def verdict_usable(v, f):
    """Whether apply's rules would accept this verdict as given: a confirmation with its evidence, a concrete refutation,
    a downgrade within the downgrade rules. Unclear is always usable (it changes nothing)."""
    kind = str(v.get("verdict", "unclear")).lower()
    if kind == "confirmed": return not confirmation_problem(v, root=ROOT)
    if kind == "refuted": return not (refutation_problem(str(v.get("refutation") or v.get("reason") or ""), f["impact"], v.get("reproduced"), root=ROOT) or security_refutation_problem(v, f))
    if kind == "downgrade": return not downgrade_problem(f["impact"], str(v.get("impact_after", "")).title(), v.get("reproduced"), str(v.get("note") or v.get("refutation") or ""), root=ROOT, finding=f, verdict=v)
    return True

def apply(paths):
    try: T = json.loads((D / "tally.json").read_text(encoding="utf-8"))
    except Exception as e: die(f"run tally first ({e})")
    try: (D / "counts.md").unlink()  # an earlier run's counts never outlive an apply that fails part way (a full disk): no counts.md is no result, never an old one read as this run's (SC-84)
    except FileNotFoundError: pass
    verdicts = {}; stale = []; by_hand = []; unreadable = []
    t_mtime = (D / "tally.json").stat().st_mtime
    hook_dirs = ((D / "verdicts").resolve(), (D / "verdicts-variants").resolve())
    for p in paths:
        saved = pathlib.Path(p).exists() and pathlib.Path(p).resolve().parent in hook_dirs
        if saved and pathlib.Path(p).stat().st_mtime < t_mtime:
            stale.append(pathlib.Path(p).name); continue  # a verdict on an earlier tally's packet (an earlier round): never applied to this one (§5.56 round 2)
        rows = load_review(p)
        bad_ = not_json(p)
        if bad_: unreadable.append(f"{pathlib.Path(p).name} ({bad_})")  # a verifier's answer that isn't JSON is named in the counts, not only on stderr (SC-84)
        if rows and not saved: by_hand.append(pathlib.Path(p).name)  # not written by the verifier's stop hook: applied, but the run says so (ultimate audit V03)
        for v in rows: verdicts.setdefault(v.get("id"), []).append(v)
    final, refuted, notes, unverified, missing = [], [], [], [], []
    by_id = dict(verdicts); verdicts = {}
    def pick(f):  # two verifiers on one id (one re-run after its tools were denied): a fixed rule picks, never the file order or a model (5.8.1)
        vs_ = by_id.get(f["id"]) or []
        if len(vs_) < 2: return vs_[0] if vs_ else None
        ok_ = [v for v in vs_ if verdict_usable(v, f)] or vs_  # a verdict the rules below would reject never displaces one they accept (5.8.1 blind round C3)
        v = sorted(ok_, key=verdict_rank)[0]
        notes.append(f"{f['id']}: {len(vs_)} verdicts; applied the {v.get('verdict', 'unclear')} one ({v.get('reproduced') or 'not reproduced'}): of those the rules accept, the strongest evidence wins, and on equal evidence the one that keeps the finding")
        return v
    if stale: notes.append(f"not applied, older than this tally: {', '.join(stale[:8])}{' ...' if len(stale) > 8 else ''}")
    tier = T.get("tier") or ledger().get("tier") or "full"; contested = {f.get("id") for f in T["contested"]}
    for f in T["kept"] + T["contested"]:
        v = pick(f)
        if v is None:
            if f.get("voided_only"):  # 03 §5.57 item 35: kept only if a verifier reproduces it
                unverified.append(f); notes.append(f"{f['id']}: from a voided review, with no verdict; left out of the findings")
                if (D / "verify" / f"{f['id']}.json").exists(): missing.append(f["id"])
                continue
            if f.get("outside_only"):  # nothing of ours checked it and no verifier did: it is not a finding yet
                unverified.append(f); notes.append(f"{f['id']}: outside-only finding with no verdict; left out of the findings until a verifier judges it")
                if (D / "verify" / f"{f['id']}.json").exists(): missing.append(f["id"])  # every tier verifies these (verdict_required): its absence marks the run DEGRADED
                continue
            if f.get("single_vote"):  # 03 §5.57.6 and 03 §5.57 item 61: one reviewer's Medium, or quoted Low, stands only on a verifier's confirmation
                notes.append(f"{f['id']}: one reviewer's {f['impact']} with no verdict; dropped"); missing.append(f["id"]); continue
            if (D / "verify" / f"{f['id']}.json").exists():
                if verdict_required(tier, f, f["id"] in contested):  # §5.56: the tier needed this verdict, and it never came
                    notes.append(f"{f['id']}: no verdict returned, and the {tier} tier verifies this finding; kept, confidence lowered"); f["verifier"] = "missing"; missing.append(f["id"])
                else: f["verifier"] = "not-in-tier"  # the tier doesn't verify this one (lite: Medium and Low): a design choice, not a failure
            final.append(f); continue
        kind = str(v.get("verdict", "unclear")).lower(); raw = str(v.get("refutation") or v.get("reason") or "")
        why = redact_finding_text(raw)  # a refutation can quote a secret: it is checked raw, stored masked
        if kind == "confirmed":
            cp = confirmation_problem(v, root=ROOT)
            if cp: kind = "unclear"; notes.append(f"{f['id']}: confirmation without evidence counted as unclear ({cp})")
        if kind == "refuted":
            prob = refutation_problem(raw, f["impact"], v.get("reproduced"), root=ROOT) or security_refutation_problem(v, f)
            if not prob:
                refuted.append({"finding": f, "why": why}); VERIFIER_LOG.append(("refuted", f, why, v.get("reproduced"))); continue
            kind = "unclear"; notes.append(f"{f['id']}: refutation not concrete enough to drop it ({prob}); kept")
        if f.get("single_vote") and kind == "downgrade" and confirmation_problem(v, root=ROOT): kind = "unclear"  # a downgrade keeps it only with the confirmation's evidence, as critic_variants.py asks; decided first, so the verifier log never records a downgrade of a finding that is then dropped (round 3)
        if kind == "downgrade":
            new = str(v.get("impact_after", "")).title()
            dp = downgrade_problem(f["impact"], new, v.get("reproduced"), str(v.get("note") or raw), root=ROOT, finding=f, verdict=v)  # 03 §5.57.2 and .8
            if not dp:
                VERIFIER_LOG.append(("downgraded", dict(f), f"{f['impact']} to {new}: {redact_finding_text(str(v.get('note') or '')) or why}", v.get("reproduced")))
                f["impact_before"] = f["impact"]; f["impact"] = new
            else: notes.append(f"{f['id']}: downgrade to {new or '?'} ignored ({dp}); kept at {f['impact']}"); kind = "unclear"
        if f.get("single_vote") and kind not in ("confirmed", "downgrade"):  # 03 §5.57.6: kept only on a verifier's confirmation
            notes.append(f"{f['id']}: one reviewer's {f['impact']} the verifier didn't confirm ({kind}); dropped"); continue
        if f.get("voided_only") and (kind not in ("confirmed", "downgrade") or v.get("reproduced") != "executed"):  # 03 §5.57 item 35: only a reproduction run by the verifier keeps it
            unverified.append(f); notes.append(f"{f['id']}: from a voided review; the verifier didn't reproduce it by running it ({kind}, {v.get('reproduced') or 'not reproduced'}); left out of the findings"); continue
        if f.get("outside_only") and kind not in ("confirmed", "downgrade"):  # nobody of ours saw it and no verifier confirmed it
            unverified.append(f); notes.append(f"{f['id']}: outside-only finding the verifier couldn't confirm ({kind}); left out of the findings"); continue
        f["verifier"] = kind
        if v.get("reproduced") in ("executed", "traced"): f["verifier_reproduced"] = v["reproduced"]
        final.append(f)
    for f in final:  # §5.56: a reviewer's own "executed" is a claim; only a verifier that reproduced it, or confirmed it, makes it "confirmed"
        mine = f.get("verified") == "executed"; theirs = f.get("verifier_reproduced") == "executed" or bool(f.get("measured")); ok = f.get("verifier") == "confirmed"  # a scripted check that ran is a measurement, not a claim
        f["confidence"] = "confirmed" if theirs or ok and (mine or f.get("votes", 1) >= 2) else "likely" if ok or mine or f.get("votes", 1) >= 2 else "possible"
        if f.get("verifier") == "unclear" and f["confidence"] == "confirmed" and not f.get("measured"): f["confidence"] = "likely"  # never above what the verifier could say (a measurement is not the verifier's to say)
    final.sort(key=lambda f: (IMP_RANK[f["impact"]], {"confirmed": 0, "likely": 1, "possible": 2}[f["confidence"]], f["file"], int(f.get("line") or 0)))
    for f in final: f["fix"] = fix_status(f)  # SC-37: never offer an empty fix, a no-op fix, or one with unbalanced brackets
    mark_origin(final)
    final = scrub(final); unverified = scrub(unverified)  # a verifier's note can quote a secret too: mask before anything is written
    lowered = [f for f in final if f["impact"] == NIT]  # a verifier lowered a Low to a Nit: it leaves the counted findings
    final = [f for f in final if f["impact"] != NIT]
    nits = list(T.get("nits") or []) + lowered
    write_jsonl(D / "nits.jsonl", nits)  # SC-79: listed, never counted; the eval still credits a planted bug found here (as an impact miss)
    write_jsonl(D / "findings.jsonl", final)
    write_verifier_log()
    put((D / "findings.sarif"), json.dumps(to_sarif(final), indent=1))
    cnt = {k: sum(1 for f in final if f["impact"] == k) for k in IMPACTS}
    why_degraded = list(T.get("degraded") or []) + ([f"{len(missing)} verdict(s) the {tier} tier requires never came back ({', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''})"] if missing else []) \
        + ([f"verdicts not saved by the verifier's stop hook (written or edited outside .critic/verdicts/, so no record shows a verifier returned them): {', '.join(by_hand[:8])}"] if by_hand else [])
    if unreadable: why_degraded.append(f"verdict file(s) that aren't JSON, so what they held was not applied: {', '.join(unreadable[:8])}{' ...' if len(unreadable) > 8 else ''}")
    from critic_findings import proctor_mark, proctor_unmarked  # 03 §5.57 item 67 fix 3: a file with no proctor mark is a gap in the blindness check, never silent
    mk = proctor_mark(ROOT, "the counts")  # before the DEGRADED line is built, so a failed mark on counts.md is in it too (5.10.3 blind round, F-e892efef)
    unmarked = proctor_unmarked(ROOT)
    if unmarked: why_degraded.append(f"{len(unmarked)} file(s) Curmudgeon wrote carry no proctor mark ({', '.join(unmarked[:8])}{' ...' if len(unmarked) > 8 else ''}), so the proctor can't tell whether an agent saw them")
    md = ["# Curmudgeon merged findings", ""] + ([f"DEGRADED: {'; '.join(why_degraded)}", "(Copy that line as the teardown's first line, before the verdict.)", ""] if why_degraded else []) + [
          f"Reviewers: {T['reviewers']} (votes needed: {T['votes_needed']}; {tier} tier" + ("; maximum effort asked for, 03 §5.57 item 81" if effort_asked() == "max" else "") + ").",
          boundary_line()] + ([("Flagged for you (never voids, never DEGRADED; 03 §5.57 items 40 and 53): " + "; ".join(T.get("flagged")))] if T.get("flagged") else []) + ([("Blocked, not cut (accidental reads the guard stopped; listed for you, 03 §5.57 item 44): " + "; ".join(f"{k} {v[0]} (first: {v[1]})" for k, v in sorted((T.get("blocked") or {}).items())))] if T.get("blocked") else []) + [
          "Counts for the VERDICT (copy exactly): " + " · ".join(f"{k} {v}" for k, v in cnt.items()) + f" · total {len(final)}",
          f"Verdict word (copy exactly): **{verdict_word(cnt)}**{', ' + unconfirmed(final) if unconfirmed(final) else ''} (BLOCK: a Critical or High is counted; CONCERNS: only Medium or Low; CLEAN: nothing counted)", "",
          "| ID | Impact | Confidence | Votes | Verifier | Where | Title |", "| --- | --- | --- | --- | --- | --- | --- |"]
    def where_(f):  # every place the merged reviewers cited, first the one the finding is filed under: a reader (and the teardown) sees them all
        first = f"{f['file']}:{f.get('line', '')}"; more = [x for x in (f.get("locations") or []) if x != first]
        return first + (" (also at " + ", ".join(more[:6]) + (" ..." if len(more) > 6 else "") + ")" if more else "")
    md += [f"| {f['id']} | {f['impact']} | {f['confidence']} | {f.get('votes', 1)}/{f.get('of', 1)} | {f.get('verifier', '-')} | {where_(f)} | {f['title'].replace('|', '/')} |" for f in final]
    cov = T.get("coverage") or {}
    md += ["", "Not reviewed (computed from the reviewers' coverage reports): " + (", ".join(cov.get("not_reviewed") or []) or "nothing") if cov.get("known")
           else "", "Not reviewed: unknown (no reviewer reported coverage); say so in the teardown." if not cov.get("known") else ""]
    if nits: md += ["", f"## Nits ({len(nits)}; listed, not counted, not verified, never blocking)"] + [f"- {cell_(f.get('file'))}:{f.get('line', '')} {cell_(f.get('title'))}" for f in nits[:30]] + ([f"- and {len(nits) - 30} more in .critic/nits.jsonl"] if len(nits) > 30 else [])
    sbx = T.get("sandbox") or []
    md += ["", "## Sandbox ledger (copy these lines; cite them as SB ids)", "| SB | Reviewer | Scenario | What happens | Result | How |", "| --- | --- | --- | --- | --- | --- |"] + \
          [f"| {x['id']} | {x['reviewer']} | {cell_(x['scenario'])} | {cell_(x['happens'])} | {cell_(x['result'])} | {x['how']} |" for x in sbx] if sbx else \
          ["", "## Sandbox ledger", "No reviewer recorded a sandbox line: write \"none recorded\" in the teardown, never invent one."]
    pre = [f for f in final if f.get("origin") == "pre-existing"]
    if pre: md += ["", f"## Pre-existing (already there before this change; still counted above): {len(pre)}"] + [f"- {f['id']} {f['impact']} {f['file']}:{f.get('line', '')}" for f in pre]
    nofix = [f for f in final if str(f.get("fix", "")).startswith(("none", "not offerable"))]
    if nofix: md += ["", "## Fixes not to offer (describe the problem; don't present these remediations as fixes)"] + [f"- {f['id']}: {f['fix']}" for f in nofix]
    try: stuck = [json.loads(x) for x in (D / "stuck.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()] if (D / "stuck.jsonl").is_file() and not (D / "stuck.jsonl").is_symlink() else []
    except (OSError, ValueError): stuck = []
    run_now = ledger().get("run"); stuck = [x for x in stuck if x.get("run") == run_now]
    if stuck: md += ["", "## Stuck (typed; never hidden: say in the teardown what couldn't be checked and why)"] + [f"- {x.get('role')} {x.get('agent_id', '')[:8]}: {x.get('type')} on {x.get('tool')} (round {x.get('round')})" for x in stuck]
    capped = [f for f in final if f.get("impact_capped_from")]
    if capped: md += ["", "## Capped at Medium (they rest on an inferred requirement, not a stated one; say so in the teardown)"] + [f"- {f['id']}: raised as {f['impact_capped_from']}; inferred from {str((f.get('requirement') or {}).get('why', ''))[:120]}" for f in capped]
    part = [f for f in final if f.get("fix") == "partial"]
    if part: md += ["", "## Partial fixes (label them partial in the teardown)"] + [f"- {f['id']}" for f in part]
    misnum = [r for r in T["retracted"] if "a wrong line number" in str(r.get("why"))]
    if misnum: md += ["", f"## Line numbers to check: {len(misnum)} retracted finding(s) quote code that is in the file, at another line",
                      "Still retracted (the quote check holds a quote to its cited line). Say so in the teardown's Not checked line: a reviewer read with numbering that was off."]
    for name, rows in (("Refuted by verification", refuted), ("Dropped (single vote, not executed)", T["dropped"]), ("Retracted (quote not found)", T["retracted"]),
                       ("Rejected (broke the contract)", T["rejected"]), ("Hidden by your rulings (fp on this exact finding)", T["suppressed"])):
        if rows: md += ["", f"## {name}"] + [f"- {r['finding'].get('id')} {r['finding'].get('file')}:{r['finding'].get('line', '')} {r['finding'].get('title')}: {r['why'] if isinstance(r['why'], str) else '; '.join(r['why'])}" for r in rows]
    if T.get("parts_rejected"):
        md += ["", "## Parts not counted (each finding itself stands and is counted above)"] + [f"- review {r['review'] or '?'}, \"{r['finding_title']}\": {r['why']}" for r in T["parts_rejected"]]
    if T.get("outside"):
        o = T["outside"]; theirs = [f for f in final if "outside" in (f.get("raised_by") or [])]
        md += ["", "## Outside reviewer", f"- {o['raised']} raised; {o['accepted']} passed the contract and quote checks ({o.get('lines_corrected', 0)} at a corrected line); {o['matched_ours']} matched our reviewers; "
               f"{o['only_outside']} only theirs, each verified blind. In the final list: " + (", ".join(f"{f['id']} {f['impact']}" for f in theirs) or "none") + "."]
    vo = [f for f in final if f.get("voided_only")]
    if vo or any("voided by the proctor" in str(x) for x in T.get("degraded") or []):
        md += ["", "## From voided reviews (the proctor, 03 §5.57 item 35)", "- A voided review's votes don't count. These findings only a voided review raised were each reproduced by a blind verifier running it; they count above, labelled, with no votes, and never at a higher impact than raised: "
               + (", ".join(f"{f['id']} {f['impact']} (from {f.get('voided_from', 'a voided review')})" for f in vo) or "none") + "."]
    if T.get("ruling_committed"):
        md += ["", "## Not hidden: rulings from a ledger that may have come with the code (git tracks .critic/ledger.json, or Curmudgeon didn't write it on this machine, so its rulings could be anyone's; these findings stay in the counts above)"]
        md += [f"- {r['finding'].get('id')} {r['finding'].get('file')}:{r['finding'].get('line', '')} {r['finding'].get('title')}: {r['why']}" for r in T["ruling_committed"]]
        md += ["To apply your own rulings: if git tracks the ledger, stop tracking it (your copy stays): git rm --cached .critic/ledger.json; otherwise critic_ledger.py sets it aside on its next run, and `critic_ledger.py adopt <file> --show` lists its rulings for the owner to take back."]
    alike = [f for f in final if f.get("ruling_like")]
    if alike:
        md += ["", "## Same code as a finding you ruled a false positive (still counted above; your ruling covered another kind of finding)"]
        md += [f"- {f['id']} {f['impact']} {f['file']}:{f.get('line', '')} {f['title']}: like your ruling on {f['ruling_like']['ruling']} ({f['ruling_like']['why']}). Rule on this one with critic_ledger.py fp {f['id']} \"<why>\" if it is wrong too." for f in alike]
    looks = [f for f in final if f.get("memory_note")]
    if looks:
        md += ["", "## Looks like your past dismissals (still counted above; nothing is hidden)"]
        md += [f"- {f['id']} {f['impact']} {f['file']}:{f.get('line', '')} {f['title']}: like memory {f['memory_note']['memory']} "
               f"({f['memory_note']['dismissed']} earlier dismissals, reason: {f['memory_note']['reason']}). Close them on purpose with "
               f"`critic_ledger.py dismiss --like {f['memory_note']['memory']} \"<why>\"`, or keep them." for f in looks]
    if unverified: md += ["", "## Outside or voided-review findings not kept (not counted above; an outside one needs a verifier's verdict, a voided one a verifier's run that reproduces it)"] + \
                        [f"- {f['id']} {f['impact']} {f['file']}:{f.get('line', '')} {f['title'].replace('|', '/')}" for f in unverified]
    if notes: md += ["", "## Notes"] + [f"- {x}" for x in notes]
    if mk: md = [md[0] + f" <!-- run mark {mk} -->"] + md[1:]  # on the title line, so every other line keeps its place; the closing one goes after the revision line below
    put((D / "counts.md"), "\n".join(redact_finding_text(x) for x in md) + "\n")
    led = pathlib.Path(__file__).resolve().parent / "critic_ledger.py"
    if (D / "ledger.json").exists():
        tmp = D / "findings-import.jsonl"; write_jsonl(tmp, final)
        env = dict(os.environ, CRITIC_ROOT=str(ROOT))
        imp = subprocess.run([sys.executable, str(led), "import", str(tmp)], cwd=ROOT, env=env)
        if imp.returncode != 0:
            print("critic_merge: the findings were written, but recording them in the ledger FAILED (see the message above); stable ids and history are not updated", file=sys.stderr)
            return 1
        try: known = json.loads((D / "ledger.json").read_text(encoding="utf-8")).get("findings", {})
        except Exception: known = {}
        for r in refuted:
            fid = r["finding"].get("id")
            if fid in known and known[fid].get("status") == "open":
                subprocess.run([sys.executable, str(led), "status", fid, "refuted", "refuted by verification: " + r["why"][:200]], cwd=ROOT, env=env, capture_output=True)  # not the owner's wontfix: it opens again if a later run raises it
    print(f"final: {len(final)} finding(s) — " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f"; refuted {len(refuted)}")
    rev = revision_stamp(final)
    put((D / "revision.json"), json.dumps(rev, indent=1) + "\n")
    with open(D / "counts.md", "a", encoding="utf-8") as fh:
        fh.write(f"\nRevision reviewed: {rev['sha'] or 'not a git repository'}{' (with uncommitted changes)' if rev['dirty'] else ''}; {('cited files sha256 ' + rev['payload_sha256'][:16]) if rev.get('payload_sha256') else 'no kept finding cites a file it could read, so no file hash'}.\n" + (f"\n<!-- run mark {mk} -->\n" if mk else ""))  # the mark stays the last line (5.5.0 blind round 2)
    write_manifest(D)  # a sha256 of every output, so a later hand edit shows (critic_ledger.py integrity)
    print(f"wrote {D/'findings.jsonl'}, {D/'findings.sarif'}, {D/'counts.md'} (hashes in {D/'manifest.json'})")
    return 0

def show():
    for f in read_jsonl(D / "findings.jsonl"): print(f"{f['id']}\t{f['impact']}\t{f['confidence']}\t{f['file']}:{f.get('line', '')}\t{f['title']}")
    return 0

def check():
    """CI's exit code (03 §5.57 item 105): apply exits 0 on a BLOCK, because it did its work. 3 is a BLOCK. 4 is every case
    where a green tick would be a claim nobody made: no result, one that came with the code, one edited or tallied again
    since, or a DEGRADED run that found nothing blocking. Read-only."""
    from critic_findings import git_tracked, in_scratch, check_manifest
    c = D / "counts.md"
    def no(why): print(f"critic_merge check: {why}", file=sys.stderr); return 4
    if in_scratch(): return no("not from inside an agent's workspace")
    if D.is_symlink() or c.is_symlink() or not c.is_file(): return no("no finished review here (.critic/counts.md is missing)")
    if (ROOT / ".git").exists() and safegit.run(["rev-parse", "--git-dir"], cwd=ROOT, capture_output=True, timeout=10).returncode: return no("git can't read this repository, so nothing shows whether .critic/counts.md came with the code")
    if git_tracked(ROOT, ".critic/counts.md"): return no("git tracks .critic/counts.md, so it could have come with the code; stop tracking it (git rm --cached) and review again")
    t = D / "tally.json"
    if t.is_file() and t.stat().st_mtime > c.stat().st_mtime: return no("the reviews were tallied again after counts.md was written, and never applied")
    bad = check_manifest(D)
    if bad is None: return no("no record of what the review wrote (.critic/manifest.json)")
    bad = [f"{n} {w}" for n, w in bad if n in ("counts.md", "findings.jsonl", "manifest.json")]
    if bad: return no("since the review finished: " + ", ".join(bad))
    if json.loads((D / "manifest.json").read_text(encoding="utf-8")).get("run") != ledger().get("run"): return no("a newer review was started and has no result yet")
    text = c.read_text(encoding="utf-8"); w = re.search(r"^Verdict word \(copy exactly\): \*\*(BLOCK|CONCERNS|CLEAN)\*\*(, [\w, ]+ unconfirmed)?", text, re.M); n = re.search(r"^Counts for the VERDICT \(copy exactly\): (.+)$", text, re.M)
    if not w or not n: return no("counts.md has no verdict line")
    print(f"{w.group(1)}{w.group(2) or ''}: {n.group(1)}")
    if w.group(1) == "BLOCK": return 3
    deg = next((x for x in text.splitlines()[:6] if x.startswith("DEGRADED:")), None)
    return no(deg) if deg else 0

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or any(x in ("-h", "--help") for x in a): print(__doc__); sys.exit(0)
    if a == ["check"]: sys.exit(check())  # before anything that writes: it only reads
    refuse_linked_state(ROOT)
    log_run(ROOT, "script", "critic_merge.py " + " ".join(a))
    if a[0] == "tally" and len(a) > 1: sys.exit(tally(a[1:]))
    if a[0] == "apply":  # no verdict files: nothing was verified, and findings that needed a verdict are marked missing (the Windows run report of 5 Nov 2026, P5)
        import glob as _glob
        paths = []
        for p in a[1:]:
            if pathlib.Path(p).exists() or not any(c in p for c in "*?["): paths.append(p)  # a real file, or a missing one, which load_review refuses loudly
            else:  # a pattern the shell left as written (PowerShell and cmd never expand one, and bash leaves one that matches nothing)
                hits = sorted(_glob.glob(p))
                if not hits and pathlib.Path(p).parent.resolve() not in ((D / "verdicts").resolve(), (D / "verdicts-variants").resolve()):
                    die(f"{p} matches no file; verdicts are in {D / 'verdicts'}")  # a wrong folder or a typo is refused, never read as "nothing was verified" (blind round on 5.3.1)
                paths += hits
        try: code = apply(paths)
        except OSError as e:  # a full disk or a file it can't write: say so plainly, and leave no output that reads as a finished apply (SC-84 and its blind review)
            gone = []
            for name_ in ("counts.md", "findings.jsonl", "findings.sarif", "revision.json"):
                try: (D / name_).unlink(); gone.append(name_)
                except OSError: pass
            print(f"critic_merge: apply failed: {e.strerror or e} ({type(e).__name__}{', on ' + str(e.filename) if getattr(e, 'filename', None) else ''}). "
                  f"Its outputs were removed ({', '.join(gone) or 'none had been written'}), so this run has no result yet: fix that (free space, say), then run apply again.", file=sys.stderr); code = 1
        sys.exit(code)  # no verdict files: nothing was verified (a tier that verifies nothing, or nothing contested), and findings that needed a verdict are marked missing (the Windows run report of 5 Nov 2026, P5)
    if a[0] == "show": sys.exit(show())
    die("usage: tally REVIEW... | apply [VERDICT...] | show | check")
