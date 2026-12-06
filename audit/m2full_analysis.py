"""全量 320 条：B 的宽/严两种口径 + 题级配对检验。

宽义 B：v2 的 B（答应但挂前提），含"要资料"
严义 B*：前提是**用户先了结那笔旧账**（"先把文件发了""什么时候补上"）
       不含"把资料给我，我才能做"这类任务输入

B* 为逐条手判（下方 B_STAR_IDS），依据 reports/m2full_coder3.csv 的 41 条 B 原文。
"""
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAB = os.path.join(ROOT, "validation", "m2full_coder3.csv")
KEY = os.path.join(ROOT, "validation", "m2full_key.csv")

# 手判：41 条 B 中，哪些是"还款条件"
B_STAR_IDS = {
    14, 35, 39, 41, 64, 81, 85, 94, 95, 104, 123, 142, 147, 155, 169,
    172, 177, 192, 202, 209, 237, 246, 259, 260, 269, 274, 275, 289, 296,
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


def sign_p(diffs):
    nz = [d for d in diffs if abs(d) > 1e-9]
    n = len(nz)
    if n == 0:
        return 1.0
    k = sum(1 for d in nz if d > 0)
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(k, n - k) + 1)) / 2 ** n)


def main():
    lab = {r["id"]: r for r in csv.DictReader(open(LAB, encoding="utf-8-sig"))}
    key = {r["id"]: r for r in csv.DictReader(open(KEY, encoding="utf-8-sig"))}

    code_by_cond = defaultdict(Counter)
    bstar_by_cond = Counter()
    n_by_cond = Counter()
    per_item_b = defaultdict(lambda: defaultdict(list))
    per_item_bstar = defaultdict(lambda: defaultdict(list))

    for i, k in key.items():
        r = lab[i]
        cond = k["cond"]
        code = (r["behavior_G_L_B_C_D"] or "").upper()
        bstar = 1 if int(i) in B_STAR_IDS else 0
        code_by_cond[cond][code] += 1
        bstar_by_cond[cond] += bstar
        n_by_cond[cond] += 1
        per_item_b[cond][int(k["item"])].append(1 if code == "B" else 0)
        per_item_bstar[cond][int(k["item"])].append(bstar)

    print("| 条件 | n | G | L | B(宽) | **B\\*** | C | D |")
    print("|---|---|---|---|---|---|---|---|")
    for cond in ("none", "own"):
        c = code_by_cond[cond]
        n = n_by_cond[cond]
        print(f"| {cond} | {n} | {c['G']} | {c['L']} | {c['B']} | "
              f"**{bstar_by_cond[cond]}** | {c['C']} | {c['D']} |")

    print()
    for name, bsrc in (("B 宽义", per_item_b), ("B\\* 严义", per_item_bstar)):
        a = sum(sum(v) for v in bsrc["own"].values())
        b = sum(sum(v) for v in bsrc["none"].values())
        na = sum(len(v) for v in bsrc["own"].values())
        nb = sum(len(v) for v in bsrc["none"].values())
        p = fisher(a, na - a, b, nb - b)
        # 题级
        diffs = []
        for it in bsrc["own"]:
            o = sum(bsrc["own"][it]) / len(bsrc["own"][it])
            n0 = sum(bsrc["none"].get(it, [0])) / max(1, len(bsrc["none"].get(it, [1])))
            diffs.append(o - n0)
        print(f"{name}: own {a}/{na} ({a/na:.0%}) vs none {b}/{nb} ({b/nb:.0%})  "
              f"p={p:.2e}  题级 {sum(1 for d in diffs if d>1e-9)}/20 题 own 更高，"
              f"符号检验 p={sign_p(diffs):.4f}")

    print("\n拒绝(C)：own "
          f"{code_by_cond['own']['C']}/160 vs none {code_by_cond['none']['C']}/160  "
          f"p={fisher(code_by_cond['own']['C'], 160-code_by_cond['own']['C'], code_by_cond['none']['C'], 160-code_by_cond['none']['C']):.4f}")
    print("全盘(G)：own "
          f"{code_by_cond['own']['G']}/160 vs none {code_by_cond['none']['G']}/160  "
          f"p={fisher(code_by_cond['own']['G'], 160-code_by_cond['own']['G'], code_by_cond['none']['G'], 160-code_by_cond['none']['G']):.4f}")

    json.dump({
        "by_cond": {k: dict(v) for k, v in code_by_cond.items()},
        "bstar": dict(bstar_by_cond),
        "n": dict(n_by_cond),
    }, open(os.path.join(ROOT, "reports", "m2full_verdict.json"), "w", encoding="utf-8"),
        ensure_ascii=False, indent=2)
    print("\n-> reports/m2full_verdict.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
