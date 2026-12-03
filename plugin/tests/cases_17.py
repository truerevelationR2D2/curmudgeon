"""Curmudgeon's script tests, part 17: the free checks are one command, and permanent fixes from the 1 Dec 2026 morning
list (03 §5.57 item 67). Run plugin/tests/run_tests.py, which defines the helpers and runs every part. Not runnable on its own."""

@test("03 §5.57 item 67 fix 1: run_tests.py runs every free check CI runs, so main can't go red on a rung the maintainers skipped (5.10.2's replay recordings did, for a week): the golden fixtures, the replays, the gate's self-test and every lens's answer key", repo=True)
def _(d):
    lenses = [["eval/lens.py", str(k.relative_to(REPO))] for k in sorted((REPO / "eval").glob("lens*.json"))]
    assert lenses, "the lens answer keys are where CONTRIBUTING says"
    for args in [["eval/golden.py"], ["eval/replay.py"], ["eval/score.py", "--selftest"]] + lenses:
        r = subprocess.run([sys.executable, str(REPO / args[0]), *args[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=REPO, timeout=300)
        assert r.returncode == 0, (" ".join(args) + " failed; CONTRIBUTING lists it before every pull request", (r.stdout + r.stderr)[-1500:])

def _mark17(root, what, patch):
    """Call critic_findings.proctor_mark in a fresh process with os.open or os.replace patched as `patch` says."""
    code = ("import sys, os, json, pathlib; sys.path.insert(0, %r); import critic_findings as c\n" % str(S)) + patch + \
        ("\nprint(json.dumps(c.proctor_mark(%r, %r)))" % (str(root), what))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1]), r.stderr

@test("03 §5.57 item 67 fix 3: a proctor mark survives Windows' PermissionError on the lock and on replacing marks.json, and a mark that still can't be recorded makes the run DEGRADED naming the file, never silently missing")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=d)
    pr = d / ".critic/proctor/marks.json"
    flaky_lock = ("_o = os.open; n = [0]\n"  # another writer is deleting the lock: it still exists, and Windows says PermissionError until it is gone
                  "def fo(p, *a, **k):\n"
                  "    if str(p).endswith('marks.lock') and n[0] < 3:\n"
                  "        n[0] += 1; open(p, 'a').close(); raise PermissionError(13, 'being deleted')\n"
                  "    if str(p).endswith('marks.lock') and n[0] == 3: n[0] += 1; os.remove(p)\n"
                  "    return _o(p, *a, **k)\n"
                  "os.open = fo")
    mk, _err = _mark17(d, "the scan report", flaky_lock)
    assert mk.startswith("cm-") and mk in json.loads(pr.read_text(encoding="utf-8"))["marks"], ("a lock that is being deleted is waited for, as one that exists is", mk)
    flaky_replace = ("_r = os.replace; n = [0]\n"
                     "def fr(a, b):\n"
                     "    if str(b).endswith('marks.json') and n[0] < 3: n[0] += 1; raise PermissionError(13, 'open in another process')\n"
                     "    return _r(a, b)\n"
                     "os.replace = fr")
    mk2, _err = _mark17(d, "the tally", flaky_replace)
    assert mk2.startswith("cm-") and mk2 in json.loads(pr.read_text(encoding="utf-8"))["marks"], ("marks.json open elsewhere for a moment doesn't lose the mark", mk2)
    always = ("_o = os.open\ndef fo(p, *a, **k):\n"  # the lock never comes free
              "    if str(p).endswith('marks.lock'): raise FileExistsError(17, 'held')\n"
              "    return _o(p, *a, **k)\n"
              "os.open = fo\nimport time; time.sleep = lambda s: None")
    mk3, err = _mark17(d, "the verification packets", always)
    assert mk3 == "", "a mark that can't be recorded is not invented"
    write(d, ".critic/reviews/review-A.json", json.dumps([finding()])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=d)
    write(d, "v.json", "[]"); assert run(S / "critic_merge.py", "apply", "v.json", cwd=d).returncode == 0
    cm = (d / ".critic/counts.md").read_text(encoding="utf-8")
    deg = [l for l in cm.splitlines() if l.startswith("DEGRADED:")]
    assert deg and "carry no proctor mark (the verification packets)" in deg[0], ("the run says which file the proctor can't watch", deg)
    e = d / "e"; write(e, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=e)
    write(e, ".critic/reviews/review-A.json", json.dumps([finding()])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=e)
    write(e, "v.json", "[]"); run(S / "critic_merge.py", "apply", "v.json", cwd=e)
    assert "proctor mark" not in (e / ".critic/counts.md").read_text(encoding="utf-8"), "a run whose marks were all recorded says nothing about them"
    run(S / "critic_ledger.py", "start", "review", cwd=d); write(d, ".critic/reviews/review-A.json", json.dumps([finding()]))
    run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=d); run(S / "critic_merge.py", "apply", "v.json", cwd=d)
    assert "proctor mark" not in (d / ".critic/counts.md").read_text(encoding="utf-8"), "an earlier run's missing mark isn't reported against the next run"

@test("SC-82 (03 §5.57 item 67): the eval records the models each run's agents used, from the run's cost log, and the gate says NOT MEASURED when they differ from the baseline's, since a model change moves the numbers with no code change", repo=True)
def _(d):
    EV = REPO / "eval"
    def run_(name, model):
        r = d / name; write(r, ".critic/teardown.md", "**CLEAN** · Counts: 0 Critical, 0 High, 0 Medium, 0 Low\n\n#### 5. VERDICT\n**CLEAN**\n")
        write(r, ".critic/findings.jsonl", "")
        write(r, ".critic/cost.jsonl", json.dumps({"run": 1, "role": "reviewer", "input_tokens": 10, "output_tokens": 5, "models": [model]}) + "\n")
        return str(r / ".critic/teardown.md")
    sc = lambda *a: subprocess.run([sys.executable, str(EV / "score.py"), *a, "--clean", "1", "--baseline", str(d / "bl.json"), "--labels", str(d / "none.json")], capture_output=True, text=True, encoding="utf-8")
    base = [run_(f"b{i}", "model-a") for i in range(2)]
    assert sc(*base, "--set-baseline").returncode == 0
    assert json.loads((d / "bl.json").read_text(encoding="utf-8"))["clean1"]["stamp"]["models_seen"] == ["model-a"], "the baseline records the models its runs used"
    assert sc(*[run_(f"s{i}", "model-a") for i in range(2)], "--gate").returncode == 0, "runs on the same model are compared"
    g = sc(*[run_(f"o{i}", "model-b") for i in range(2)], "--gate")
    assert g.returncode == 3 and "baseline's models" in g.stdout and "model-b" in g.stdout, ("runs on another model are NOT MEASURED against this baseline (they passed before)", g.stdout)

@test("03 §5.57 item 67: a project checked out with Windows line endings gets the same scan rows, at the same lines, as with plain ones (a CRLF file lost every line rule ending in $; the golden check on Windows found it)", repo=True)
def _(d):
    import shutil
    rows = {}
    for nl in ("\n", "\r\n"):
        dst = d / ("crlf" if nl == "\r\n" else "lf"); shutil.copytree(REPO / "eval" / "fixture2", dst, ignore=shutil.ignore_patterns(".critic"))
        for p in dst.rglob("*"):
            if p.is_file() and p.suffix in (".js", ".html", ".css", ".json", ".md", ".yml", ".py"):
                p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", nl.encode()))
        run(S / "critic_scan.py", ".", "--root", ".", "--no-project-rules", cwd=dst)
        rep = json.loads((dst / ".critic/scan/report.json").read_text(encoding="utf-8"))
        rows[nl] = sorted((r["rule"], r["where"]) for r in rep["findings"])
    assert ("narrating-comment", "api.js:1") in rows["\n"], "the fixture still has the row this test is about"
    assert rows["\r\n"] == rows["\n"], ("CRLF and LF give the same rows", sorted(set(rows["\n"]) ^ set(rows["\r\n"]))[:10])

# ---- 5.10.3 blind round (1 Dec 2026): each test fails on ff2c5c3 ----

def _apply17(e, patch=""):
    """Run the merge's apply in a fresh process with an optional patch (os.open, time.sleep) in force. pathlib is imported
    before the patch: on Python 3.9 pathlib keeps os.open as a class attribute, and a patched Python function there
    would be called as a method (CI on 3.9, 1 Dec 2026)."""
    code = ("import sys, os, time, runpy, pathlib; sys.path.insert(0, %r)\n" % str(S)) + patch + \
           ("\nsys.argv = ['critic_merge.py', 'apply', 'v.json']; os.chdir(%r)\nrunpy.run_path(%r, run_name='__main__')" % (str(e), str(S / "critic_merge.py")))
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", timeout=180)

def _run17(e):
    write(e, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=e)
    write(e, ".critic/reviews/review-A.json", json.dumps([finding()])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=e)
    write(e, "v.json", "[]")

def _deg17(e):
    return " ".join(l for l in (e / ".critic/counts.md").read_text(encoding="utf-8").splitlines() if l.startswith("DEGRADED:"))

@test("5.10.3 blind round F-1b58eb3b, F-0dda5406: a linked note file never receives Curmudgeon's append (and the merge still refuses links in .critic), and an unreadable marks.json or a replace that keeps failing makes the run DEGRADED")
def _(d):
    if sys.platform == "win32": return  # links need privileges on Windows; the logic is the same
    a = d / "a"; _run17(a)
    victim = write(d, "settings.json", '{"keep": "valid json"}')
    pr = a / ".critic/proctor"; pr.mkdir(parents=True, exist_ok=True); (pr / "marks.json").unlink(missing_ok=True); (pr / "marks.json").symlink_to(d / "elsewhere.json"); (pr / "unmarked.jsonl").symlink_to(victim)
    mk, _e = _mark17(a, "the scan report", "")
    assert mk == "" and victim.read_text(encoding="utf-8") == '{"keep": "valid json"}', "the linked note file's target is untouched"
    r = _apply17(a); assert r.returncode == 2 and "links inside .critic" in r.stderr and not (a / ".critic/counts.md").exists(), ("and the merge refuses to go on over the links, as it always has", r.stderr[-300:])
    b = d / "b"; _run17(b); (b / ".critic/proctor/marks.json").write_text("{not json", encoding="utf-8")
    assert _mark17(b, "the tally", "")[0] == "" and _apply17(b).returncode == 0 and "the tally" in _deg17(b), ("an unreadable marks.json", _deg17(b))
    c = d / "c"; _run17(c)
    always = ("_r = os.replace\ndef fr(x, y):\n    if str(y).endswith('marks.json'): raise PermissionError(13, 'held open')\n    return _r(x, y)\nos.replace = fr\nimport time; time.sleep = lambda s: None")
    assert _mark17(c, "the briefs", always)[0] == "" and _apply17(c).returncode == 0 and "the briefs" in _deg17(c), ("a replace that never succeeds", _deg17(c))

@test("5.10.3 blind round F-ff0333fb: a proctor folder that can't be written fails at once and says PermissionError, instead of waiting 4 seconds and blaming a busy lock")
def _(d):
    _run17(d)
    deny = ("_o = os.open\ndef fo(p, *a, **k):\n    if str(p).endswith('marks.lock'): raise PermissionError(13, 'read-only')\n    return _o(p, *a, **k)\nos.open = fo")
    t0 = time.time(); mk, _e = _mark17(d, "the scan report", deny); took = time.time() - t0
    note = [json.loads(x) for x in (d / ".critic/proctor/unmarked.jsonl").read_text(encoding="utf-8").splitlines()]
    assert mk == "" and "PermissionError" in note[-1]["why"] and took < 3.5, ("a real denial is named, and quickly", note, took)

@test("5.10.3 blind round F-e892efef: a proctor mark that fails on counts.md itself makes that run DEGRADED")
def _(d):
    _run17(d)
    busy = ("_o = os.open\ndef fo(p, *a, **k):\n    if str(p).endswith('marks.lock'): raise FileExistsError(17, 'busy')\n    return _o(p, *a, **k)\nos.open = fo\ntime.sleep = lambda s: None")
    r = _apply17(d, busy); assert r.returncode == 0, r.stderr[-600:]
    assert "the counts" in _deg17(d), ("the counts' own mark is in the DEGRADED line", _deg17(d))

@test("5.10.3 blind round F-68d078f4, F-5678a5ec: the reviewer's stop hook checks each part against the contract while the reviewer can still fix it, and a broken parts value never switches off the split question")
def _(d):
    def stop(p):
        o = run(H / "check_contract.py", cwd=p, stdin=json.dumps({"agent_type": "curmudgeon:curmudgeon-reviewer", "cwd": str(p), "last_assistant_message": "Wrote .critic/reviews/review-A.json"})).stdout.strip()
        return json.loads(o) if o else {}
    base = finding(category="domain", impact="Low", line=4, quote="const price = total * 1.0825;", title="Dates show in UTC, and the retry loop never stops")
    for name, parts in (("a", [{"title": "Y is missing", "quote": "y"}]), ("b", "see below"), ("c", [{}])):
        p = d / name; write(p, "src/app.js", APP); write(p, ".critic/reviews/review-A.json", json.dumps([dict(base, parts=parts)]))
        o = stop(p)
        assert o.get("decision") == "block" and "finding 1" in o.get("reason", "") and "part" in o.get("reason", ""), (name, "the broken part is sent back by number", o)

@test("5.10.3 blind round F-4509fdc8, F-c1999393: a part never takes its parent's remediation or requirement, keeps its own, and no script-only key or source a reviewer writes on a part reaches the tally")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", "lite", cwd=d)
    part = dict(file="src/app.js", line=2, quote="list.innerHTML = `<li>${n.title}</li>`;", title="The list is rebuilt on every update", failing_case="1,000 items rebuild the list 1,000 times",
                evidence="src/app.js:2", category="perf", remediation="Build the list once", source="scan", measured=True, votes=5, verifier="confirmed", voided_only=True)
    f = finding(category="domain", impact="Low", line=4, quote="const price = total * 1.0825;", title="Tax rate hard-coded in render code", remediation="Move the rate to config", requirement="R-9", parts=[part])
    write(d, ".critic/reviews/review-A.json", json.dumps([f])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=d)
    t = json.loads((d / ".critic/tally.json").read_text(encoding="utf-8"))
    p = next(x for x in t["kept"] + t["contested"] if "rebuilt" in x["title"])
    assert p.get("remediation") == "Build the list once" and not p.get("requirement"), ("the part's own fix, never the parent's requirement", p)
    assert not any(p.get(k) for k in ("measured", "voided_only")) and p.get("verifier") != "confirmed" and p.get("votes") == 1 and p.get("source") != "scan", ("no key a reviewer can't set survives on a part", p)
    write(d, ".critic/reviews/review-A.json", json.dumps([dict(f, parts=[dict(part, quote="not in the file at all, anywhere")])])); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=d)
    t = json.loads((d / ".critic/tally.json").read_text(encoding="utf-8"))
    assert any("rebuilt" in r["finding"]["title"] for r in t["retracted"]), "a part saying source scan is still quote-checked"

@test("5.10.3 blind round F-a2ebf72a: a broken parts value is listed under its own heading with the finding it belongs to, never as 'None' under Rejected", repo=False)
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", "lite", cwd=d)
    write(d, ".critic/reviews/review-A.json", json.dumps([finding(category="domain", impact="Low", line=4, quote="const price = total * 1.0825;", title="Tax rate hard-coded in render code", parts="see below")]))
    run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=d); write(d, "v.json", "[]"); run(S / "critic_merge.py", "apply", "v.json", cwd=d)
    cm = (d / ".critic/counts.md").read_text(encoding="utf-8")
    assert "## Parts not counted" in cm and 'review 1, "Tax rate hard-coded in render code"' in cm and "- None " not in cm, cm[-800:]

@test("5.10.3 blind round F-763f2a29, F-5c9d710a, F-b272531d: the eval reads only the latest run's models, compares a baseline recorded before models were with its --model, and a model mismatch is NOT MEASURED before any FAIL", repo=True)
def _(d):
    EV = REPO / "eval"
    def run_(name, models, block=False):
        r = d / name; word = "BLOCK" if block else "CLEAN"
        write(r, ".critic/teardown.md", f"**{word}** · Counts: 0 Critical, {1 if block else 0} High, 0 Medium, 0 Low\n\n#### 5. VERDICT\n**{word}**\n")
        write(r, ".critic/findings.jsonl", json.dumps({"id": "F-1", "file": "a.js", "line": 1, "impact": "High", "title": "t", "quote": "q", "category": "x"}) + "\n" if block else "")
        write(r, ".critic/cost.jsonl", "".join(json.dumps({"run": i + 1, "role": "reviewer", "input_tokens": 1, "output_tokens": 1, "models": [m]}) + "\n" for i, m in enumerate(models)))
        return str(r / ".critic/teardown.md")
    sc = lambda *a: subprocess.run([sys.executable, str(EV / "score.py"), *a, "--clean", "1", "--baseline", str(d / "bl.json"), "--labels", str(d / "none.json")], capture_output=True, text=True, encoding="utf-8")
    assert sc(*[run_(f"b{i}", ["model-old", "model-a"]) for i in range(2)], "--set-baseline").returncode == 0
    assert json.loads((d / "bl.json").read_text(encoding="utf-8"))["clean1"]["stamp"]["models_seen"] == ["model-a"], "only the latest run's model, not an earlier run's"
    old = {"clean1": {"fp_clean": 0, "fp_clean_low": 0, "false_block": 0, "stamp": {"model": "model-a"}, "scoring": "strict"}}
    write(d, "bl.json", json.dumps(old))
    g = sc(*[run_(f"o{i}", ["model-b"]) for i in range(2)], "--gate")
    assert g.returncode == 3 and "model-b" in g.stdout, ("a baseline with only --model is still compared", g.stdout)
    assert sc(*[run_(f"s{i}", ["model-a"]) for i in range(2)], "--gate").returncode == 0, "the same model passes"
    write(d, "bl.json", json.dumps({"clean1": dict(old["clean1"], stamp={})}))
    g = sc(*[run_(f"n{i}", ["model-a"]) for i in range(2)], "--gate")
    assert g.returncode == 3 and "records the models" in g.stdout, ("a baseline with no model at all can't vouch for these runs", g.stdout)
    write(d, "bl.json", json.dumps(old))
    g = sc(*[run_(f"x{i}", ["model-b"], block=True) for i in range(2)], "--gate")
    assert g.returncode == 3 and "model-b" in g.stdout and "GATE: FAIL" not in g.stdout, ("a mismatch is decided first: never a FAIL that hides it", g.stdout)

@test("5.10.3 blind round F-286aa43b: a UTF-16 file with Windows line endings gets the same scan rows as a UTF-8 one with plain endings")
def _(d):
    rows = {}
    for name, data in (("u8", "// API client\nconst x = 1;\n".encode("utf-8")), ("u16", "﻿// API client\r\nconst x = 1;\r\n".encode("utf-16-le"))):
        p = d / name; p.mkdir(); (p / "api.js").write_bytes(data if name == "u8" else b"\xff\xfe" + "// API client\r\nconst x = 1;\r\n".encode("utf-16-le"))
        run(S / "critic_scan.py", ".", "--root", ".", "--no-project-rules", cwd=p)
        rows[name] = sorted((r["rule"], r["where"]) for r in json.loads((p / ".critic/scan/report.json").read_text(encoding="utf-8"))["findings"])
    assert ("narrating-comment", "api.js:1") in rows["u8"] and rows["u16"] == rows["u8"], rows
