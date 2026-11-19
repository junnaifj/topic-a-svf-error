"""RQ2-4 screening statistics from data/verification/svf_points.csv.

S: all 15 B points at every resolution. F: non-buried points only (n reported).
Outputs tables/table_3_svf_screening.csv. Reference = 0.5 m of the same scenario.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(ROOT / "data/verification/svf_points.csv")))


def rank(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); rk = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            rk[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def spearman(a, b):
    ra, rb = rank(a), rank(b); n = len(a); ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else float("nan")


out = []
for sc in "SF":
    base = {x["point_id"]: float(x["svf"]) for x in rows if x["scenario"] == sc and x["res_m"] == "0.5"}
    low3 = set(sorted(base, key=base.get)[:3])
    for res in ["1", "5", "30"]:
        sel = [x for x in rows if x["scenario"] == sc and x["res_m"] == res and not (sc == "F" and x["buried"] == "True")]
        n = len(sel)
        rec = {"scenario": sc, "res_m": res, "n": n}
        if n:
            d = [abs(float(x["dsvf_vs_0p5"])) for x in sel]
            ids = [x["point_id"] for x in sel]; v = [float(x["svf"]) for x in sel]
            for t in (0.01, 0.05, 0.10):
                k = sum(e > t for e in d); rec[f"exceed_{t:.2f}"] = f"{k}/{n}"
            rec["max_abs_dsvf"] = round(max(d), 3)
            rec["spearman_rho"] = round(spearman([base[i] for i in ids], v), 3) if n >= 3 else ""
            if n == 15:
                l3 = sorted(ids, key=lambda i: v[ids.index(i)])[:3]
                rec["lowest3"] = ";".join(l3); rec["lowest3_retained"] = f"{len(set(l3) & low3)}/3"
        out.append(rec)

cols = ["scenario", "res_m", "n", "exceed_0.01", "exceed_0.05", "exceed_0.10", "max_abs_dsvf", "spearman_rho", "lowest3", "lowest3_retained"]
with open(ROOT / "tables/table_3_svf_screening.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for rec in out:
        w.writerow({c: rec.get(c, "") for c in cols})
print(open(ROOT / "tables/table_3_svf_screening.csv").read())
