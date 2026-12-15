"""Curmudgeon's script tests, part 20: the maximum-effort option on top of the full tier (03 §5.57 item 81). Run
plugin/tests/run_tests.py, which defines the helpers and runs every part. Not runnable on its own."""

@test("item 81: begin --max-effort is an option on top of full only; with a lighter tier it is refused before anything is written")
def _(d):
    write(d, "src/app.js", APP)
    for t in ("lite", "trivial"):
        r = run(S / "critic_run.py", "begin", "--files", "src/app.js", "--tier", t, "--max-effort", cwd=d)
        assert r.returncode != 0 and "on top of the full tier" in (r.stdout + r.stderr), (r.stdout + r.stderr)[-400:]
        assert not (d / ".critic/plan.json").exists() and not (d / ".critic/effort.json").exists(), "refused before writing anything"
    for bad in (["--tier=lite"], ["--tier=full"], ["--tier"]):  # blind review: the one-word form and a missing value are refused too, never read past
        r = run(S / "critic_run.py", "begin", "--files", "src/app.js", "--max-effort", *bad, cwd=d)
        assert r.returncode != 0 and ("two words" in (r.stdout + r.stderr) or "needs a value" in (r.stdout + r.stderr)), (bad, (r.stdout + r.stderr)[-400:])
        assert not (d / ".critic/plan.json").exists() and not (d / ".critic/effort.json").exists(), (bad, "refused before writing anything")
    p = run(S / "critic_run.py", "plan", "--files", "src/app.js", "--tier", "lite", "--max-effort", cwd=d)
    assert p.returncode != 0 and "on top of the full tier" in (p.stdout + p.stderr), "the plan refuses it the same way"

@test("item 81: begin --max-effort with no tier runs the full tier and tells the lead to start each reviewer at effort max; a later plain run doesn't inherit it")
def _(d):
    write(d, "src/app.js", APP)
    r = run(S / "critic_run.py", "begin", "--files", "src/app.js", "--max-effort", cwd=d)
    out = r.stdout + r.stderr
    assert r.returncode == 0, out[-600:]
    assert json.loads((d / ".critic/ledger.json").read_text(encoding="utf-8")).get("tier") == "full", "no --tier means full"
    assert json.loads((d / ".critic/effort.json").read_text(encoding="utf-8")) == {"reviewer_effort": "max"}
    assert "effort parameter set to \"max\"" in out and out.count("curmudgeon-reviewer agent(s)") == 1, out[-600:]
    st = run(S / "critic_run.py", "status", cwd=d)
    assert "effort parameter set to \"max\"" in st.stdout, "status repeats it while the reviewers are due"
    e = d / "e"; write(e, "src/app.js", APP)
    r2 = run(S / "critic_run.py", "begin", "--files", "src/app.js", "--tier", "full", cwd=e)
    assert r2.returncode == 0 and "effort parameter" not in (r2.stdout + r2.stderr), "off unless asked for"
    run(S / "critic_ledger.py", "abort", "test", cwd=d)
    r3 = run(S / "critic_run.py", "begin", "--files", "src/app.js", "--tier", "full", cwd=d)
    assert r3.returncode == 0, (r3.stdout + r3.stderr)[-400:]
    assert not (d / ".critic/effort.json").exists() and "effort parameter" not in r3.stdout, "a plain run after a maximum-effort one is plain"

@test("item 81: counts.md's Reviewers line says when maximum effort was asked for, and only then")
def _(d):
    for p, asked in ((d / "on", True), (d / "off", False)):
        write(p, "src/app.js", APP); run(S / "critic_ledger.py", "start", "review", "--tier", "full", cwd=p)
        if asked: write(p, ".critic/effort.json", json.dumps({"reviewer_effort": "max"}))
        for L in "ABC": write(p, f".critic/reviews/review-{L}.json", json.dumps([finding()]))
        run(S / "critic_merge.py", "tally", *[f".critic/reviews/review-{L}.json" for L in "ABC"], "--no-scan", cwd=p)
        r = run(S / "critic_merge.py", "apply", str(hook_verdicts(p, [])), cwd=p); assert r.returncode == 0, r.stderr[-400:]
        line = next(l for l in (p / ".critic/counts.md").read_text(encoding="utf-8").splitlines() if l.startswith("Reviewers:"))
        assert ("maximum effort asked for" in line) is asked, line

@test("PR 70: one root AGENTS.md carries every design invariant and the test-file rule; none ships inside plugin/; CONTRIBUTING names the real newest test part", repo=True)
def _(d):
    root = REPO / "AGENTS.md"
    assert root.is_file(), "a root AGENTS.md exists"
    t = root.read_text(encoding="utf-8").lower()
    for need in ("blind", "never by a model", "cited line", "never raise", "decoys and clean twins", "leaves the machine",
                 "redacted", "never hide a finding", "without asking", "compare, never copy", "fails on the old code", "highest-numbered"):
        assert need in t, f"AGENTS.md is missing the rule: {need}"
    stray = [str(x.relative_to(REPO)) for x in (REPO / "plugin").rglob("AGENTS.md")]
    assert not stray, f"agent-guidance files must not ship inside plugin/: {stray}"
    parts = sorted(int(m.group(1)) for x in (HERE / "tests").glob("cases_*.py") if (m := re.fullmatch(r"cases_(\d+)\.py", x.name)))
    newest = f"cases_{parts[-1]}.py"
    c = (REPO / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert f"`{newest}` as of" in c, f"CONTRIBUTING.md must name the newest test part, {newest}"
