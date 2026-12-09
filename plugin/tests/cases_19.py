"""Curmudgeon's script tests, part 19: SC-84, fault injection. Each test breaks one thing a real run can meet (a
verifier's answer that isn't JSON, a reviewer stopped by a usage limit, a full disk, a second session on the same
checkout) and checks that the run ends in a safe state and that the teardown's source, counts.md, names what was
lost. Run plugin/tests/run_tests.py, which defines the helpers and runs every part. Not runnable on its own."""

def _run19(p, tier="full", letters="ABC", rows=None):
    write(p, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", tier, cwd=p)
    for L in letters: write(p, f".critic/reviews/review-{L}.json", json.dumps(rows if rows is not None else [finding()]))
    return run(S / "critic_merge.py", "tally", *[f".critic/reviews/review-{L}.json" for L in letters], "--no-scan", cwd=p)

def _degraded19(p):
    return next((l for l in (p / ".critic/counts.md").read_text(encoding="utf-8").splitlines() if l.startswith("DEGRADED:")), "")

@test("SC-84: a verifier's answer that isn't JSON is named in counts.md's DEGRADED line, not only on stderr, and the finding it should have judged is marked as missing its verdict")
def _(d):
    _run19(d)
    v = hook_verdicts(d, []); v.write_text("{the verifier ran out of tokens here", encoding="utf-8")
    r = run(S / "critic_merge.py", "apply", str(v), cwd=d); assert r.returncode == 0, r.stderr[-400:]
    deg = _degraded19(d)
    assert f"{v.name} (not JSON)" in deg, ("the broken answer is named", deg)
    assert "verdict(s) the full tier requires never came back" in deg, deg
    e = d / "e"; _run19(e)
    w = hook_verdicts(e, []); w.write_text(json.dumps({"id": "F-x", "verdict": "refuted"}) + "\nnot json\n", encoding="utf-8")
    run(S / "critic_merge.py", "apply", str(w), cwd=e)
    assert f"{w.name} (1 of 2 lines not JSON)" in _degraded19(e), ("a half-broken answer says how much was lost", _degraded19(e))
    c = d / "c"; _run19(c)
    cut = hook_verdicts(c, []); cut.write_text('```json\n[{"id": "F-x", "verdict": "refuted"}]\n```\n[{"id": "F-y", "verd', encoding="utf-8")
    run(S / "critic_merge.py", "apply", str(cut), cwd=c)
    assert f"{cut.name} (not valid JSON; read in part)" in _degraded19(c), ("a cut-off answer that still yields a row is named (blind review)", _degraded19(c))
    f = d / "f"; _run19(f); good = hook_verdicts(f, [])
    run(S / "critic_merge.py", "apply", str(good), cwd=f)
    assert "aren't JSON" not in _degraded19(f), "an empty list is a readable answer"

@test("SC-84: a reviewer that never wrote its review (stopped by a usage limit or a crash) is named in the DEGRADED line when the rest are tallied by hand, in the full tier only")
def _(d):
    _run19(d, letters="A")
    run(S / "critic_merge.py", "apply", cwd=d)
    deg = _degraded19(d)
    assert "the full tier runs 3 reviewer(s), but review-B.json, review-C.json were not in this tally" in deg, deg
    e = d / "e"; _run19(e, tier="lite", letters="A"); run(S / "critic_merge.py", "apply", cwd=e)
    assert "were not in this tally" not in _degraded19(e) and "was not in this tally" not in _degraded19(e), ("lite runs one reviewer", _degraded19(e))
    f = d / "f"; _run19(f, letters="ABC"); run(S / "critic_merge.py", "apply", cwd=f)
    assert "not in this tally" not in _degraded19(f), _degraded19(f)
    g = d / "g"; write(g, "src/app.js", APP); write(g, ".critic/reviews/review-A.json", json.dumps([finding()]))
    run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=g)
    assert not any("not in this tally" in x for x in json.loads((g / ".critic/tally.json").read_text(encoding="utf-8"))["degraded"]), "no run started: nothing to compare with (blind review)"

@test("SC-84: a full disk while apply writes the counts ends with a plain message and no counts.md at all, never the last run's counts read as this run's, and stamp refuses until apply succeeds")
def _(d):
    _run19(d, tier="lite", letters="A", rows=[finding(impact="Low")]); run(S / "critic_merge.py", "apply", cwd=d)
    assert "CONCERNS" in (d / ".critic/counts.md").read_text(encoding="utf-8")
    time.sleep(0.05); _run19(d, tier="lite", letters="A", rows=[finding(impact="High")])
    full = ("import sys, errno, pathlib, runpy; sys.argv = ['critic_merge.py', 'apply']; sys.path.insert(0, %r)\n"
            "_w = pathlib.Path.write_text\n"
            "def w(self, *a, **k):\n    if 'counts.md' in self.name: raise OSError(errno.ENOSPC, 'No space left on device', str(self))\n    return _w(self, *a, **k)\n"
            "pathlib.Path.write_text = w\nrunpy.run_path(%r, run_name='__main__')") % (str(S), str(S / "critic_merge.py"))
    r = subprocess.run([sys.executable, "-c", full], cwd=d, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "apply failed: No space left on device" in r.stderr and "Traceback" not in r.stderr, (r.returncode, r.stderr[-600:])
    assert not (d / ".critic/counts.md").exists(), "the last run's counts (CONCERNS) are gone, so nobody copies them as this run's (BLOCK)"
    assert not (d / ".critic/findings.jsonl").exists() and not list((d / ".critic").glob(".counts.md.*.tmp")), "no output reads as a finished apply, and no temporary file is left (blind review)"
    st = run(S / "critic_run.py", "status", cwd=d)
    assert "write the teardown" not in st.stdout, ("the run isn't shown as ready for its teardown", st.stdout[-300:])
    write(d, ".critic/last-review.md", "CONCERNS\n")
    s = run(S / "critic_ledger.py", "stamp", "src/app.js", cwd=d)
    assert s.returncode != 0 and "has no counts.md of its own" in (s.stdout + s.stderr), (s.stdout + s.stderr)[-500:]
    assert run(S / "critic_merge.py", "apply", cwd=d).returncode == 0 and "BLOCK" in (d / ".critic/counts.md").read_text(encoding="utf-8"), "apply again, once there is room"
    late = ("import sys, errno, pathlib, runpy; sys.argv = ['critic_merge.py', 'apply']; sys.path.insert(0, %r)\n"
            "_w = pathlib.Path.write_text\n"
            "def w(self, *a, **k):\n    if 'revision.json' in self.name: raise OSError(errno.ENOSPC, 'No space left on device', str(self))\n    return _w(self, *a, **k)\n"
            "pathlib.Path.write_text = w\nrunpy.run_path(%r, run_name='__main__')") % (str(S), str(S / "critic_merge.py"))
    r = subprocess.run([sys.executable, "-c", late], cwd=d, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "revision.json" in r.stderr and not (d / ".critic/counts.md").exists(), ("a failure after counts.md is written removes it too, and says which file", r.stderr[-400:])

@test("SC-84 blind review: stamp refuses a teardown copied from counts.md when the run was tallied again after it, and passes a normal finished run")
def _(d):
    _run19(d, tier="lite", letters="A", rows=[finding(impact="Low")]); run(S / "critic_merge.py", "apply", cwd=d)
    tw = run(S / "critic_ledger.py", "stamp", "src/app.js", cwd=d).stdout + ""
    time.sleep(0.05); run(S / "critic_merge.py", "tally", ".critic/reviews/review-A.json", "--no-scan", cwd=d)
    write(d, ".critic/last-review.md", "CONCERNS\n")
    s = run(S / "critic_ledger.py", "stamp", "src/app.js", cwd=d)
    assert s.returncode != 0 and "the tally changed after counts.md" in (s.stdout + s.stderr), (s.stdout + s.stderr)[-400:]
    run(S / "critic_merge.py", "apply", cwd=d); time.sleep(0.05)
    write(d, ".critic/last-review.md", (d / ".critic/last-review.md").read_text(encoding="utf-8"))
    s2 = run(S / "critic_ledger.py", "stamp", "src/app.js", cwd=d)
    assert "the tally changed after counts.md" not in (s2.stdout + s2.stderr) and "has no counts.md of its own" not in (s2.stdout + s2.stderr), (s2.stdout + s2.stderr)[-400:]

@test("SC-84: a second session on the same checkout can't start a run while the first run's agents are working; it says how to go on, and --replace or abort lets it")
def _(d):
    write(d, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=d)
    _ws(d, "r1")  # an agent's private copy, made now: the first run is working
    r = run(S / "critic_ledger.py", "start", "review", cwd=d)
    assert r.returncode != 0 and "still in progress" in (r.stdout + r.stderr) and "--replace" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:]
    assert any((d / ".critic/scratch").glob("*/payload")), "the first run's copy is untouched"
    b = run(S / "critic_run.py", "begin", "--files", "src/app.js", "--tier", "lite", cwd=d)
    assert b.returncode != 0 and "still in progress" in (b.stdout + b.stderr), (b.stdout + b.stderr)[-400:]
    assert not (d / ".critic/plan.json").exists() and not (d / ".critic/change-map.json").exists(), "begin stopped before writing anything"
    run(S / "critic_ledger.py", "abort", "the other session crashed", cwd=d)
    assert run(S / "critic_ledger.py", "start", "review", cwd=d).returncode == 0, "a stopped run no longer blocks a new one"
    e = d / "e"; write(e, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=e); _ws(e, "r1")
    assert run(S / "critic_ledger.py", "start", "review", "--replace", cwd=e).returncode == 0, "--replace starts anyway"
    f = d / "f"; write(f, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=f); _ws(f, "r1")
    for pl in (f / ".critic/scratch").glob("*/payload"):
        old = time.time() - 3600
        for q in (pl, pl.parent, pl.parent / "notes"):
            if q.exists(): os.utime(q, (old, old))
    assert run(S / "critic_ledger.py", "start", "review", cwd=f).returncode == 0, "a copy untouched for an hour is left over, not a live agent"
    g = d / "g"; write(g, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=g); _ws(g, "r1")
    for pl in (g / ".critic/scratch").glob("*/payload"):
        fut = time.time() + 86400; os.utime(pl, (fut, fut)); os.utime(pl.parent, (fut, fut))
    assert run(S / "critic_ledger.py", "start", "review", cwd=g).returncode == 0, "a time in the future (a skewed clock) is no sign of life (blind review)"
    h = d / "h"; write(h, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", cwd=h); _ws(h, "r1"); time.sleep(0.02)
    write(h, ".critic/last-review.md", "CLEAN\n")
    assert run(S / "critic_ledger.py", "start", "review", cwd=h).returncode == 0, "a run with its teardown written is finished, even if a copy was left (blind review)"

@test("SC-85b: every held-out case carries its source and licence, its bug and clean files, a key that points into the bug file, and a task for each file in the death match", repo=True)
def _(d):
    R = HERE.parent / "eval"; root = R / "heldout"
    cases = sorted(x for x in root.iterdir() if x.is_dir() and re.fullmatch(r"ho\d+", x.name)) if root.is_dir() else []
    assert len(cases) >= 10, [c.name for c in cases]
    tasks = {t["id"]: t for t in json.loads((R / "deathmatch.json").read_text(encoding="utf-8"))["tasks"]}
    for c in cases:
        src = (c / "SOURCE.md").read_text(encoding="utf-8")
        assert re.search(r"https://github\.com/[\w.-]+/[\w.-]+/commit/[0-9a-f]{40}", src) and "**Licence:**" in src, c.name
        assert (c / "LICENSE.upstream").read_text(encoding="utf-8").strip(), c.name
        bug = list((c / "bug").iterdir()); clean = list((c / "clean").iterdir())
        assert len(bug) == 1 and len(clean) == 1 and bug[0].name == clean[0].name and bug[0].read_bytes() != clean[0].read_bytes(), c.name
        n = len(bug[0].read_text(encoding="utf-8").splitlines())
        for k in json.loads((c / "key.json").read_text(encoding="utf-8")).values():
            assert k["file"] == bug[0].name and k["at"] and k["any"], c.name
            assert all(f == bug[0].name and 1 <= a <= b <= n for f, a, b in k["at"]), (c.name, k["at"])
        t, tc = tasks.get(c.name), tasks.get(c.name + "-clean")
        assert t and t["fixture"] == f"heldout/{c.name}/bug" and t["key"] == f"heldout/{c.name}/key.json", c.name
        assert tc and tc["fixture"] == f"heldout/{c.name}/clean" and tc.get("clean"), c.name
