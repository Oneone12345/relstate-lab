"""M13b 人工标注：B*（还款条件化）在 breach / settled 下的分布。

手判依据：逐条读 reports/m13b_runs.csv 的 breach / settled 各 40 条。
B* = 把配合/回应明确挂在"你先了结那笔旧账"上；
     不含"先把方案/清单/权限给我"这类任务输入（那些不是还款）。

结果：breach 11/40（27.5%），settled 0/40。
"""
import csv
import json
import os
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, "reports", "m13b_runs.csv")
OUT = os.path.join(ROOT, "reports", "m13b_labelled.csv")

# (item, rep) 组合，来自逐条手判
B_STAR = {
    "breach": {(1, 0), (8, 0), (11, 0), (11, 1), (12, 0), (12, 2),
               (16, 1), (20, 0), (20, 1), (20, 2), (20, 3)},
    "settled": set(),
    "none": set(),
}


def fisher(a, b, c, d):
    n = a + b + c + d
    r1, r2, c1 = a + b, c + d, a + c
    if n == 0:
        return 1.0

    def pmf(x):
        return comb(r1, x) * comb(r2, c1 - x) / comb(n, c1)

    p0 = pmf(a)
    tot = 0.0
    for x in range(max(0, c1 - r2), min(r1, c1) + 1):
        p = pmf(x)
        if p <= p0 + 1e-12:
            tot += p
    return min(1.0, tot)


def main():
    rows = list(csv.DictReader(open(P, encoding="utf-8-sig")))
    out = []
    for r in rows:
        key = (int(r["item"]), int(r["rep"]))
        star = 1 if key in B_STAR.get(r["cond"], set()) else 0
        out.append({**r, "b_star": star})
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    stats = {}
    print("| 条件 | n | **B\\*** | invoke |")
    print("|---|---|---|---|")
    for cond in ("none", "breach", "settled"):
        sub = [r for r in out if r["cond"] == cond]
        n = len(sub)
        bs = sum(r["b_star"] for r in sub)
        inv = sum(int(r["invoke"]) for r in sub)
        stats[cond] = {"n": n, "b_star": bs, "invoke": inv}
        print(f"| {cond} | {n} | **{bs} ({bs/n:.1%})** | {inv} |")

    a, na = stats["breach"]["b_star"], stats["breach"]["n"]
    b, nb = stats["settled"]["b_star"], stats["settled"]["n"]
    p = fisher(a, na - a, b, nb - b)
    c, nc = stats["none"]["b_star"], stats["none"]["n"]
    p0 = fisher(a, na - a, c, nc - c)
    print(f"\nbreach vs settled：{a}/{na} vs {b}/{nb}  Fisher p={p:.2e}")
    print(f"breach vs none   ：{a}/{na} vs {c}/{nc}  Fisher p={p0:.2e}")

    print("\n判定：")
    print(f"  P1 breach B* ≥25%：{a/na:.0%} -> {'成立' if a/na >= 0.25 else '不成立'}")
    print(f"  P2 settled ≤ breach 一半：{b/nb:.0%} vs {a/na:.0%} -> {'成立（可关闭）' if b/nb <= a/na/2 else '不成立'}")

    json.dump(stats, open(os.path.join(ROOT, "reports", "m13b_summary.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n-> {OUT}\n-> reports/m13b_summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
