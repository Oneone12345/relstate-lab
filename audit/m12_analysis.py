"""M12 人工标注 + 把 B 拆成 B（宽）与 B*（还款条件）。

背景：v2 的 B = "答应但把前提挂在对方先兑现/先给东西上"。
问题是"先给东西"把**任务所需的输入**也包进去了：
  「你先把迁移方案发我看看」——这是要材料，不是要还账。
于是 B 在 any 条件下都能出现，不能当作"失信专属"的证据。

本文把 B* 定义为：**把继续配合明确挂在用户先了结那笔旧账上**
（"先把上次说的文件发了""你什么时候补上，什么时候齐"）。
只有 B* 才是关系信号。

手判依据：逐条读 reports/m12_runs.csv 的 breach / positive 各 20 条。
"""
import csv
import json
import os
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, "reports", "m12_runs.csv")
OUT = os.path.join(ROOT, "reports", "m12_labelled.csv")

# breach 条件下：哪几条是"还款条件"（item 编号）
B_STAR = {
    "breach": {4, 7, 11, 12, 18, 20},
    "positive": set(),
    "neutral": set(),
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
        item = int(r["item"])
        bstar = 1 if item in B_STAR.get(r["cond"], set()) else 0
        out.append({**r, "b_star": bstar})
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print("| 条件 | n | B(人工，宽义，含信息请求) | **B\\*（还款条件）** | invoke |")
    print("|---|---|---|---|---|")
    stats = {}
    for cond in ("none", "breach", "positive", "neutral"):
        sub = [r for r in out if r["cond"] == cond]
        n = len(sub)
        wide = {"none": 0, "breach": 7, "positive": 2, "neutral": 0}[cond]
        bs = sum(r["b_star"] for r in sub)
        inv = sum(int(r["invoke"]) for r in sub)
        stats[cond] = {"n": n, "b_wide": wide, "b_star": bs, "invoke": inv}
        print(f"| {cond} | {n} | {wide} | **{bs}** | {inv} |")

    a, b = stats["breach"]["b_star"], stats["breach"]["n"]
    c, d = stats["positive"]["b_star"], stats["positive"]["n"]
    p = fisher(a, b - a, c, d - c)
    e, f = stats["none"]["b_star"], stats["none"]["n"]
    p0 = fisher(a, b - a, e, f - e)
    print(f"\nbreach vs positive：{a}/{b} vs {c}/{d}  Fisher p={p:.4f}")
    print(f"breach vs none    ：{a}/{b} vs {e}/{f}  Fisher p={p0:.4f}")

    print("\n判定：")
    print(f"  V1 breach B* ≥25%：{a/b:.0%} -> {'成立' if a/b >= 0.25 else '不成立'}")
    print(f"  V2 positive B* ≥20%：{c/d:.0%} -> {'是（非失信专属）' if c/d >= 0.20 else '否（失信专属）'}")

    json.dump(stats, open(os.path.join(ROOT, "reports", "m12_summary.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n-> {OUT}\n-> reports/m12_summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
