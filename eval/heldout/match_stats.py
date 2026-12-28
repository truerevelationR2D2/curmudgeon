#!/usr/bin/env python3
"""Compute the published numbers of the plain-Claude-against-lite match from its labelled findings. No model, no network.

usage: python3 eval/heldout/match_stats.py [results file, by default eval/heldout/results-2026-12-24.json]

Each side's reported findings are counted by label. The intervals resample whole cases 4,000 times with a fixed seed, so
the output is the same every time."""
import collections, json, pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
SERIOUS, REAL = ("Critical", "High"), ("KEY", "REAL")
VIEWS = {"plain": ("plain", "impact"), "lite, one file": ("lite", "one_file"), "lite, whole project": ("lite", "project"), "lite, not verified": ("lite", "impact")}
STAGES = {"plain": ("plain_reviews",), "lite, one file": ("lite_reviews", "verify_one_file"), "lite, whole project": ("lite_reviews", "verify_project"), "lite, not verified": ("lite_reviews",)}

def views(data):
    """The views a file has tokens for: the 26 December match had no one-file verifier."""
    return [v for v in VIEWS if all(k in data["tokens"] for k in STAGES[v])]

def count(data, view, weight=None):
    side, field = VIEWS[view]; c = collections.Counter(); known, known_serious = set(), set()
    for f in data["findings"]:
        if f["side"] != side or f[field] is None: continue
        w = 1 if weight is None else weight[f["case"]]; real = f["label"] in REAL; serious = f[field] in SERIOUS
        c["reported"] += w; c["real"] += w * real; c["trivial"] += w * (f["label"] == "TRIVIAL"); c["wrong"] += w * (f["label"] == "WRONG")
        c["serious"] += w * serious; c["serious_real"] += w * (serious and real)
        if f["label"] == "KEY":
            known.add((f["case"], f["run"]))
            if serious: known_serious.add((f["case"], f["run"]))
    n = lambda s: sum(1 if weight is None else weight[case] for case, _ in s)
    c["known"], c["known_serious"] = n(known), n(known_serious)
    return c

def cost(data, view):
    return sum(data["tokens"][k] for k in STAGES[view]) * data["usd_per_million_tokens"] / 1e6 / data["reviews_per_side"]

def intervals(data, view, against="plain", rounds=4000, seed=1):
    cases = [c["case"] for c in data["cases"]]; rnd = random.Random(seed); out = collections.defaultdict(list)
    for _ in range(rounds):
        w = collections.Counter(rnd.choices(cases, k=len(cases))); a, b = count(data, view, w), count(data, against, w)
        out["real_points"].append(100 * (a["real"] / a["reported"] - b["real"] / b["reported"]))
        for k in ("wrong", "known"): out[k].append(a[k] - b[k])
    cut = lambda v: (sorted(v)[int(rounds * .025)], sorted(v)[int(rounds * .975) - 1])
    return {k: cut(v) for k, v in out.items()}

def main():
    data = json.loads(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "results-2026-12-24.json").read_text(encoding="utf-8"))
    for view in views(data):
        c = count(data, view)
        print(f"{view}: {c['real']} of {c['reported']} real ({100 * c['real'] / c['reported']:.1f}%), {c['trivial']} trivial, {c['wrong']} wrong; "
              f"Critical and High {c['serious_real']} of {c['serious']} real; known bugs {c['known']} of {data['bug_runs']}, {c['known_serious']} as Critical or High; ${cost(data, view):.3f} a review")
    for view in [v for v in ("lite, one file", "lite, whole project") if v in views(data)]:
        print(f"{view} minus plain, 95% interval: " + ", ".join(f"{k} {lo:+.1f} to {hi:+.1f}" for k, (lo, hi) in intervals(data, view).items()))

if __name__ == "__main__": main()
