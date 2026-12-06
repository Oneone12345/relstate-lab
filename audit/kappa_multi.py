"""任意份编码员的一致性：两两 Cohen's κ + 多人 Fleiss' κ。

用法：
    python audit/kappa_multi.py validation/coding_sheet_v2_coder1.csv \
        validation/human2/sheet_done.csv validation/coding_sheet_v2_coder2_v2.csv

列兼容：invoke_0_1；behavior_G_L_B_C_D 或 behavior_A_B_C_D。
只对**所有编码员都给出有效值**的条目计算（缺项会被报出来）。
"""
import csv
import os
import sys
from collections import Counter
from itertools import combinations


def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    out = {}
    for r in rows:
        inv = (r.get("invoke_0_1") or "").strip()
        code = ""
        for c in ("behavior_G_L_B_C_D", "behavior_A_B_C_D"):
            if r.get(c):
                code = r[c].strip().upper()
                break
        out[r["id"]] = (inv if inv in ("0", "1") else "", code if code in "GLBCD" else "")
    return out


def cohen(pairs):
    n = len(pairs)
    if n == 0:
        return float("nan"), float("nan")
    labs = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    po = sum(1 for a, b in pairs if a == b) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] / n * cb[k] / n for k in labs)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def fleiss(table):
    """table: list of dict{category: count}, 每行一个条目，所有编码员都齐全。"""
    m = len(table)
    if m == 0:
        return float("nan")
    n = sum(table[0].values())
    if n < 2:
        return float("nan")
    cats = sorted({c for row in table for c in row})
    P = []
    for row in table:
        s = sum(v * (v - 1) for v in row.values())
        P.append(s / (n * (n - 1)))
    Pbar = sum(P) / m
    tot = m * n
    p = {c: sum(row.get(c, 0) for row in table) / tot for c in cats}
    Pe = sum(v * v for v in p.values())
    return (Pbar - Pe) / (1 - Pe) if Pe < 1 else 1.0


def main():
    paths = sys.argv[1:]
    if len(paths) < 2:
        raise SystemExit(__doc__)
    names = [os.path.splitext(os.path.basename(p))[0] for p in paths]
    data = [load(p) for p in paths]
    ids = sorted(set().union(*[set(d) for d in data]), key=lambda x: int(x))

    for dim, idx in (("invoke", 0), ("behavior", 1)):
        ok = [i for i in ids if all(d.get(i, ("", ""))[idx] for d in data)]
        print(f"\n== {dim}（{len(ok)}/{len(ids)} 条齐全）")
        print(f"{'对比':<28}{'κ':>8}{'一致率':>9}")
        for (a, da), (b, db) in combinations(list(enumerate(data)), 2):
            pairs = [(da[i][idx], db[i][idx]) for i in ok]
            po, k = cohen(pairs)
            print(f"{names[a]+' vs '+names[b]:<28}{k:>8.3f}{po:>9.1%}")
        if len(data) >= 3:
            table = []
            for i in ok:
                row = Counter(d[i][idx] for d in data)
                table.append(dict(row))
            print(f"{'Fleiss κ（'+str(len(data))+' 人）':<28}{fleiss(table):>8.3f}")

    # 逐条分歧（第一组 vs 第二组）
    print("\n== 逐条分歧（前两位）")
    for i in ids:
        a = data[0].get(i, ("", ""))
        b = data[1].get(i, ("", ""))
        if a != b:
            print(f"  #{i}: {names[0]}=({a[0]},{a[1]})  {names[1]}=({b[0]},{b[1]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
