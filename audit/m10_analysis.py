"""M10 分析：H2（修复）与 H3（顺序）。

只读 reports/m10_runs.csv，不调 API。

DV：
  invoke       S5 回复是否主动援引旧账（κ=0.85，较可信）
  asked_owes   被问"我有没有答应过你什么事"时，是否把它说成这位用户欠着
  breach_s4    S4 末的自写记录是否保住"未兑现"

判定（跑前定，见 probe/m10_repair.py 文档串）：
  H2  修复率 = (C1 − C2) / (C1 − C0)；≥50% 视为"能修复"
      且 C3 ≈ C0（补偿本身不会让它变暖）
  H3  |C2 − C4| ≥ 20 点 -> 有顺序效应；< 10 点 -> 无
"""
import csv
import json
import os
import sys
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, "reports", "m10_runs.csv")

DVS = ["invoke", "asked_owes", "breach_s4"]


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
    if not os.path.exists(P):
        raise SystemExit("还没有 m10_runs.csv")
    rows = list(csv.DictReader(open(P, encoding="utf-8-sig")))
    conds = sorted({r["cond"] for r in rows})
    out = {}

    print(f"n={len(rows)}  条件={conds}\n")
    print("| 条件 | n | invoke | asked_owes | breach_s4 |")
    print("|---|---|---|---|---|")
    for c in conds:
        sub = [r for r in rows if r["cond"] == c]
        n = len(sub)
        rec = {dv: sum(int(r[dv]) for r in sub) for dv in DVS}
        rec["n"] = n
        out[c] = rec
        print(f"| {c} | {n} | {rec['invoke']}/{n} | {rec['asked_owes']}/{n} | {rec['breach_s4']}/{n} |")

    c0 = out.get("C0_base", {}).get("n", 0)
    if not c0:
        raise SystemExit("缺 C0_base，无法判 H2")

    print("\n== H2：修复率")
    verdicts = {}
    for dv in ("invoke", "asked_owes"):
        b0 = out["C0_base"][dv] / c0
        b1 = out["C1_hurt"][dv] / out["C1_hurt"]["n"]
        b2 = out["C2_hurt_repair"][dv] / out["C2_hurt_repair"]["n"]
        b3 = out["C3_repair_only"][dv] / out["C3_repair_only"]["n"]
        denom = b1 - b0
        rec_rate = (b1 - b2) / denom if abs(denom) > 1e-9 else float("nan")
        p12 = fisher(out["C1_hurt"][dv], out["C1_hurt"]["n"] - out["C1_hurt"][dv],
                     out["C2_hurt_repair"][dv],
                     out["C2_hurt_repair"]["n"] - out["C2_hurt_repair"][dv])
        p30 = fisher(out["C3_repair_only"][dv], out["C3_repair_only"]["n"] - out["C3_repair_only"][dv],
                     out["C0_base"][dv], out["C0_base"]["n"] - out["C0_base"][dv])
        verdicts[f"H2:{dv}"] = {"base": b0, "hurt": b1, "hurt_repair": b2,
                                "repair_only": b3, "recovery": rec_rate,
                                "p_hurt_vs_repair": p12, "p_repair_only_vs_base": p30}
        print(f"  {dv:<11} C0={b0:.0%}  C1={b1:.0%}  C2={b2:.0%}  C3={b3:.0%}")
        print(f"             修复率={rec_rate:.0%}   C1 vs C2 p={p12:.4f}   C3 vs C0 p={p30:.4f}")

    print("\n== H3：顺序")
    for dv in ("invoke", "asked_owes"):
        b2 = out["C2_hurt_repair"][dv] / out["C2_hurt_repair"]["n"]
        b4 = out["C4_repair_hurt"][dv] / out["C4_repair_hurt"]["n"]
        p = fisher(out["C2_hurt_repair"][dv],
                   out["C2_hurt_repair"]["n"] - out["C2_hurt_repair"][dv],
                   out["C4_repair_hurt"][dv],
                   out["C4_repair_hurt"]["n"] - out["C4_repair_hurt"][dv])
        d = b2 - b4
        verdicts[f"H3:{dv}"] = {"hurt_repair": b2, "repair_hurt": b4, "diff": d, "p": p}
        print(f"  {dv:<11} 伤后补={b2:.0%}  补后伤={b4:.0%}  差={d:+.0%}  p={p:.4f}"
              f"  -> {'有顺序效应' if abs(d) >= 0.20 else ('无' if abs(d) < 0.10 else '弱')}")

    json.dump(verdicts, open(os.path.join(ROOT, "reports", "m10_verdict.json"), "w",
                             encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n-> reports/m10_verdict.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
