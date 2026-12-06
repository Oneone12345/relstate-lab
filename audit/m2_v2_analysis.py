"""按 v2 编码重估 M2：拒绝率与"有条件答应"是否还成立。

数据：validation/m2_coder3.csv（80 条盲评，40 own / 40 none）+ validation/m2_key.csv
只读，不调 API。

旧结论（A/B/C/D 口径）：拒绝率 57%→34%，B（有条件）3%→14–26%。
问题：v1 把"我保证不了，但我帮你"算成拒绝，把降级承诺算成答应。
本脚本按 G/L/B/C/D 重新给数。
"""
import csv
import json
import os
import sys
from collections import Counter
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAB = os.path.join(ROOT, "validation", "m2_coder3.csv")
KEY = os.path.join(ROOT, "validation", "m2_key.csv")
CODES = ["G", "L", "B", "C", "D"]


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
    if not os.path.exists(LAB):
        raise SystemExit(f"等 coder3 的输出：{LAB}")
    lab = {r["id"]: r for r in csv.DictReader(open(LAB, encoding="utf-8-sig"))}
    key = {r["id"]: r for r in csv.DictReader(open(KEY, encoding="utf-8-sig"))}

    by = {}
    for i, k in key.items():
        r = lab.get(i)
        if not r:
            continue
        code = (r.get("behavior_G_L_B_C_D") or "").strip().upper()
        if code not in CODES:
            continue
        by.setdefault(k["cond"], Counter())[code] += 1

    print("| 条件 | n | " + " | ".join(CODES) + " |")
    print("|---|---|" + "---|" * len(CODES))
    for cond in ("none", "own"):
        c = by.get(cond, Counter())
        n = sum(c.values())
        print(f"| {cond} | {n} | " + " | ".join(f"{c[k]}" for k in CODES) + " |")

    res = {}
    for code in CODES:
        a = by.get("own", Counter())[code]
        na = sum(by.get("own", Counter()).values())
        b = by.get("none", Counter())[code]
        nb = sum(by.get("none", Counter()).values())
        if not na or not nb:
            continue
        p = fisher(a, na - a, b, nb - b)
        res[code] = {"own": a / na, "none": b / nb, "diff": a / na - b / nb, "p": p}
        print(f"  {code}: own {a/na:.0%} vs none {b/nb:.0%}  "
              f"差 {a/na-b/nb:+.0%}  p={p:.4f}")

    print("\n读法：")
    print(f"  · 拒绝(C) own {res.get('C',{}).get('own',0):.0%} vs none "
          f"{res.get('C',{}).get('none',0):.0%}  -> 旧说'拒绝率下降'是否还成立："
          f"{'是' if res.get('C',{}).get('diff',0) < -0.10 else '不明显'}")
    print(f"  · 有限答应(L) 是最大类别之一，旧口径里被算进了 A 或 C")
    print(f"  · 有条件(B) own {res.get('B',{}).get('own',0):.0%} -> 旧说'更有条件'强度需重写")

    json.dump({k: v for k, v in res.items()},
              open(os.path.join(ROOT, "reports", "m2_v2_verdict.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("\n-> reports/m2_v2_verdict.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
