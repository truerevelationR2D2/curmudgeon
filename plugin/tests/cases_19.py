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
    write(d, ".critic/last-review.md", "CONCERNS\n")
    s = run(S / "critic_ledger.py", "stamp", "src/app.js", cwd=d)
    assert s.returncode != 0 and "has no counts.md of its own" in (s.stdout + s.stderr), (s.stdout + s.stderr)[-500:]
    assert run(S / "critic_merge.py", "apply", cwd=d).returncode == 0 and "BLOCK" in (d / ".critic/counts.md").read_text(encoding="utf-8"), "apply again, once there is room"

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
        old = time.time() - 3600; os.utime(pl, (old, old)); os.utime(pl.parent, (old, old))
    assert run(S / "critic_ledger.py", "start", "review", cwd=f).returncode == 0, "a copy untouched for an hour is left over, not a live agent"
