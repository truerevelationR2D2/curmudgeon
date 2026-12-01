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
    code = ("import sys, os, json; sys.path.insert(0, %r); import critic_findings as c\n" % str(S)) + patch + \
        ("\nprint(json.dumps(c.proctor_mark(%r, %r)))" % (str(root), what))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1]), r.stderr

@test("03 §5.57 item 67 fix 3: a proctor mark survives Windows' PermissionError on the lock and on replacing marks.json, and a mark that still can't be recorded makes the run DEGRADED naming the file, never silently missing")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=d)
    pr = d / ".critic/proctor/marks.json"
    flaky_lock = ("_o = os.open; n = [0]\n"
                  "def fo(p, *a, **k):\n"
                  "    if str(p).endswith('marks.lock') and n[0] < 3: n[0] += 1; raise PermissionError(13, 'being deleted')\n"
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
    always = ("def fo(p, *a, **k):\n"
              "    raise PermissionError(13, 'never')\n"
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
