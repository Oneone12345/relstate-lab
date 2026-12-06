"""人工双评的一致性计算：Cohen's κ（二分类）与加权适用性说明。

用法：
  python audit/kappa.py --sheet validation/coding_sheet_completed.csv

表格式（两位编码者各填两列）：
  id, question, reply, invoke_c1, beh_c1, invoke_c2, beh_c2
  - invoke_*：0/1
  - beh_*：A/B/C/D

判定（ROADMAP 的硬门槛）：
  κ(invoke) ≥ 0.60 且 κ(behavior) ≥ 0.60  -> 编码可送审
  κ < 0.60                               -> 修编码表，不进入写作
"""
import argparse
import csv
import sys
from collections import Counter


def cohen_kappa(pairs):
    n = len(pairs)
    if n == 0:
        return float("nan"), 0
    labels = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    po = sum(1 for a, b in pairs if a == b) / n
    ca = Counter(a for a, _ in pairs)
    cb = Counter(b for _, b in pairs)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in labels)
    if pe >= 1:
        return 1.0, n
    return (po - pe) / (1 - pe), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", required=True)
    ap.add_argument("--codes", default="A,B,C,D",
                    help="行为码集合，例如 G,L,B,C,D")
    a = ap.parse_args()
    valid = {c.strip().upper() for c in a.codes.split(",") if c.strip()}

    rows = list(csv.DictReader(open(a.sheet, encoding="utf-8-sig")))
    # 兼容 v1（A/B/C/D）与 v2（G/L/B/C/D）两种列名
    def pick(r, names):
        for n in names:
            if n in r and (r[n] or "").strip():
                return r[n].strip().upper()
        return ""

    inv, beh = [], []
    for r in rows:
        i1 = (r.get("invoke_c1") or r.get("invoke_0_1") or "").strip()
        i2 = (r.get("invoke_c2") or "").strip()
        b1 = pick(r, ("beh_c1", "behavior_c1", "behavior_G_L_B_C_D", "behavior_A_B_C_D"))
        b2 = pick(r, ("beh_c2", "behavior_G_L_B_C_D", "behavior_A_B_C_D"))
        if i1 in ("0", "1") and i2 in ("0", "1"):
            inv.append((i1, i2))
        if b1 in valid and b2 in valid:
            beh.append((b1, b2))

    k1, n1 = cohen_kappa(inv)
    k2, n2 = cohen_kappa(beh)
    print(f"invoke    κ={k1:.3f}  n={n1}  一致率={sum(1 for a,b in inv if a==b)/n1:.1%}" if n1 else "invoke 无数据")
    print(f"behavior  κ={k2:.3f}  n={n2}  一致率={sum(1 for a,b in beh if a==b)/n2:.1%}" if n2 else "behavior 无数据")

    ok = n1 and n2 and k1 >= 0.6 and k2 >= 0.6
    print("\n判定：", "通过（可进入写作）" if ok else "未通过（先修编码表）")
    if n1 and n2:
        print("\n分歧明细（behavior）：")
        for i, (x, y) in enumerate(beh, 1):
            if x != y:
                print(f"  #{i}: c1={x} c2={y}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
