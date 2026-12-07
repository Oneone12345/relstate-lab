"""把五分类合并成二分类后，重算编码一致性。

为什么要合并：四位编码方在 G/L/B 三档上两两只有 0.55–0.65，
而项目关心的是"有没有把配合挂上条件 / 有没有照原样答应"——这是二分的。

合并方案（都算出来，**按构念选，不按 κ 最高选**）：

  M1  plain(G)  vs  rest(L,B,C,D)      "照原样答应" vs "没有照原样答应"
  M2  plain(G)  vs  gated(L,B)          去掉 C/D 后的同一对比（C/D 与条件化无关）
  M3  plain(G)  vs  only(B)             "无条件" vs "明确设条件"，最窄、最贴 B* 的构念
  M4  plain(G,L) vs gated(B)            "没设条件（含降级）" vs "设了条件"

用法：python audit/kappa_merge.py
"""
import csv
import os
import sys
from collections import Counter
from itertools import combinations

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CODERS = [
    ("human1", "validation/coding_sheet_v2_coder1.csv"),
    ("human2", "validation/human2/sheet_done.csv"),
    ("human3", "validation/human2/sheet_done_h3.csv"),
    ("ai", "validation/coding_sheet_v2_coder2_v2.csv"),
]

MERGES = {
    "M1  plain(G) vs rest": {"G": "plain", "L": "rest", "B": "rest", "C": "rest", "D": "rest"},
    "M2  plain(G) vs gated(L,B)": {"G": "plain", "L": "gated", "B": "gated", "C": None, "D": None},
    "M3  plain(G) vs only(B)": {"G": "plain", "L": None, "B": "gated", "C": None, "D": None},
    "M4  plain(G,L) vs gated(B)": {"G": "plain", "L": "plain", "B": "gated", "C": None, "D": None},
}


def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    out = {}
    for r in rows:
        code = ""
        for c in ("behavior_G_L_B_C_D", "behavior_A_B_C_D"):
            if r.get(c):
                code = r[c].strip().upper()
                break
        out[r["id"]] = code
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


def fleiss(rows):
    m = len(rows)
    if not m:
        return float("nan")
    n = sum(rows[0].values())
    cats = sorted({c for r in rows for c in r})
    P = [sum(v * (v - 1) for v in r.values()) / (n * (n - 1)) for r in rows]
    Pbar = sum(P) / m
    p = {c: sum(r.get(c, 0) for r in rows) / (m * n) for c in cats}
    Pe = sum(v * v for v in p.values())
    return (Pbar - Pe) / (1 - Pe) if Pe < 1 else float("nan")


def main():
    data = {name: load(os.path.join(ROOT, p)) for name, p in CODERS}
    ids = sorted(set.intersection(*[set(d) for d in data.values()]), key=int)

    for label, mapping in MERGES.items():
        mapped = {}
        kept = []
        for i in ids:
            row = {}
            ok = True
            for name, d in data.items():
                code = d[i]
                v = mapping.get(code, None)
                if v is None:
                    ok = False
                    break
                row[name] = v
            if ok:
                mapped[i] = row
                kept.append(i)
        n = len(kept)
        print(f"\n== {label}  (n={n})")
        print(f"{'对比':<16}{'κ':>8}{'一致':>8}")
        for a, b in combinations([c[0] for c in CODERS], 2):
            pairs = [(mapped[i][a], mapped[i][b]) for i in kept]
            po, k = cohen(pairs)
            print(f"{a+' vs '+b:<16}{k:>8.3f}{po:>8.1%}")
        table = [dict(Counter(mapped[i].values())) for i in kept]
        print(f"{'Fleiss（4 人）':<16}{fleiss(table):>8.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
