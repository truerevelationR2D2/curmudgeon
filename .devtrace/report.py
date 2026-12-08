"""devtrace report: turns a trace folder into report.md (development only, never shipped).

usage: python3 report.py TRACE_DIR [--slow SECONDS]
Reads events.jsonl, samples.jsonl and stacks-*.txt and writes TRACE_DIR/report.md:
  1. what ran: Python processes by script, with count, median and longest wall time, CPU time and exit codes
  2. hooks: each Curmudgeon hook's calls and times (the hook name comes from start.py's argument)
  3. slow processes (over --slow, default 5 s) and processes that never wrote an end line (killed, or still running)
  4. stalls: processes the sampler saw alive with no CPU use, with what they waited on
  5. stacks: the last stack dump of every process that ran past DEVTRACE_HANG
  6. subprocesses: the slowest commands the traced scripts started, and any that failed to start
  7. the machine: peak load, lowest free memory and disk
"""
import collections, glob, json, os, statistics, sys


def load(path):
    out = []
    if not os.path.exists(path): return out
    for line in open(path, encoding="utf-8", errors="replace"):
        try: out.append(json.loads(line))
        except ValueError: pass
    return out


def name_of(argv):
    a = [str(x) for x in (argv or [])]
    if not a: return "?"
    base = os.path.basename(a[0]) or a[0]
    if base == "start.py" and len(a) > 1: return "hook " + os.path.basename(a[1])
    if base in ("-c", "-m") and len(a) > 1: return f"python {base} {a[1][:40]}"
    return base


def main():
    d = sys.argv[1]; slow = float(sys.argv[sys.argv.index("--slow") + 1]) if "--slow" in sys.argv else 5.0
    ev, smp = load(os.path.join(d, "events.jsonl")), load(os.path.join(d, "samples.jsonl"))
    starts = {e["pid"]: e for e in ev if e.get("ev") == "start"}
    ends = {e["pid"]: e for e in ev if e.get("ev") == "end"}
    subs = [e for e in ev if e.get("ev") == "sub"]
    L = [f"# devtrace report: {d}", ""]
    if starts:
        t0, t1 = min(e["t"] for e in starts.values()), max([e["t"] for e in ev] or [0])
        L += [f"{len(starts)} Python processes over {t1 - t0:.0f} s; {len(ends)} ended normally through Python's exit; {len(subs)} subprocesses timed.", ""]
    by = collections.defaultdict(list)
    for pid, s in starts.items(): by[name_of(s.get("argv"))].append((s, ends.get(pid)))
    L += ["## 1. What ran", "", "| Script | Runs | Median s | Longest s | CPU s (total) | Exit codes | No end line |", "|---|---|---|---|---|---|---|"]
    rows = []
    for n, xs in by.items():
        w = [e["wall"] for _, e in xs if e]; c = sum(e["cpu"] for _, e in xs if e)
        rcs = collections.Counter(str(e["rc"]) if not e.get("exc") else "exc" for _, e in xs if e)
        rows.append((max(w or [0]), n, len(xs), statistics.median(w) if w else 0, c, rcs, sum(1 for _, e in xs if not e)))
    for mx, n, k, med, c, rcs, noend in sorted(rows, reverse=True)[:40]:
        L.append(f"| {n} | {k} | {med:.2f} | {mx:.2f} | {c:.1f} | {', '.join(f'{a}×{b}' for a, b in rcs.most_common(4))} | {noend or ''} |")
    hooks = [(n, xs) for n, xs in by.items() if n.startswith("hook ")]
    if hooks:
        L += ["", "## 2. Hooks", "", "| Hook | Calls | Median s | Longest s | Over 1 s |", "|---|---|---|---|---|"]
        for n, xs in sorted(hooks, key=lambda x: -len(x[1])):
            w = [e["wall"] for _, e in xs if e]
            L.append(f"| {n[5:]} | {len(xs)} | {statistics.median(w) if w else 0:.2f} | {max(w or [0]):.2f} | {sum(1 for x in w if x > 1)} |")
    L += ["", f"## 3. Slow (over {slow:g} s) or never ended", ""]
    bad = [(e["wall"], pid) for pid, e in ends.items() if e["wall"] > slow]
    for wall, pid in sorted(bad, reverse=True)[:25]:
        L.append(f"- {wall:.1f} s, pid {pid}, exit {ends[pid]['rc']}: `{' '.join(map(str, starts.get(pid, {}).get('argv', [])))[:200]}`")
    noend = [pid for pid in starts if pid not in ends]
    for pid in noend[:25]:
        L.append(f"- **no end line** (killed, os._exit, or still running), pid {pid}: `{' '.join(map(str, starts[pid].get('argv', [])))[:200]}`")
    if not bad and not noend: L.append("None.")
    stalls = [s for s in smp if s.get("ev") == "stalled"]
    L += ["", "## 4. Stalls the sampler saw (alive, no CPU over its window)", ""]
    for s in stalls[:30]:
        L.append(f"- pid {s['pid']}, age {s['age']:.0f} s, state {s['state']}, waiting on `{s.get('wchan', '?')}`: `{s['cmd'][:160]}`" + (f"; open: {', '.join(s.get('files', [])[:6])}" if s.get("files") else ""))
    if not stalls: L.append("None.")
    L += ["", "## 5. Stack dumps (processes that ran past the hang limit)", ""]
    dumps = sorted(glob.glob(os.path.join(d, "stacks-*.txt")))
    for p in dumps[:15]:
        txt = open(p, encoding="utf-8", errors="replace").read(); parts = txt.split("Thread ")
        L += [f"**{os.path.basename(p)}** ({txt.count('Timeout (')} dumps)", "```", (txt[:300] + ("\n...\nThread " + parts[-1][:1500] if len(parts) > 1 else "")).strip(), "```"]
    if not dumps: L.append("None.")
    L += ["", "## 6. Subprocesses", ""]
    for e in sorted((e for e in subs if "wall" in e), key=lambda e: -e["wall"])[:15]:
        L.append(f"- {e['wall']:.2f} s, exit {e.get('rc', e.get('err'))}: `{str(e.get('argv'))[:160]}`")
    for e in [e for e in subs if e.get("err")][:10]: L.append(f"- **failed to start**: `{str(e.get('argv'))[:120]}`: {e['err']}")
    samples = [s for s in smp if s.get("ev") == "sample"]
    if samples:
        la = [s["load"][0] for s in samples if s.get("load")]; mem = [s["mem_free_mb"] for s in samples if s.get("mem_free_mb") is not None]
        dk = [s["disk_free_mb"] for s in samples if s.get("disk_free_mb") is not None]
        L += ["", "## 7. The machine", "", f"{len(samples)} samples; peak load {max(la or [0]):.1f}; lowest free memory {min(mem or [0])} MB; lowest free disk {min(dk or [0])} MB; most processes in the tree at once {max(s['n'] for s in samples)}."]
    open(os.path.join(d, "report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(os.path.join(d, "report.md"))


if __name__ == "__main__":
    main()
