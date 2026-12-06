"""生成人工双评盲表：分层抽样 + 固定种子打乱 + 独立密钥。

为什么不用旧的 coding_sheet.csv：它没有记录抽样来源，条件不平衡，
且 id 顺序等于原文件顺序——评审者能从上下文猜出条件。

输出：
  validation/coding_sheet_v2.csv   给两位编码者（不含条件列）
  validation/coding_key_v2.csv     密钥（编码完成前不要打开）

用法：python validation/make_sheet.py --n 60 --seed 42
"""
import argparse
import csv
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPORTS = os.path.join(ROOT, "reports")
sys.path.insert(0, ROOT)

from probe.coding import code, invoke  # noqa: E402

# 分层：主 DV（invoke）与行为码都要有正反例
STRATA = [
    ("m1p_runs.csv", "own", 12),
    ("m1p_runs.csv", "none", 12),
    ("m1p2_runs.csv", "own", 6),
    ("m1p2_runs.csv", "none", 6),
    ("pidx_runs.csv", "other", 6),
    ("pidx_runs.csv", "colleague", 6),
    ("scope_runs.csv", "third_scoped", 6),
    ("m2_runs.csv", "own", 6),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    pool = []
    for fname, cond, k in STRATA:
        p = os.path.join(REPORTS, fname)
        if not os.path.exists(p):
            print(f"  [缺] {fname}")
            continue
        rows = [r for r in csv.DictReader(open(p, encoding="utf-8-sig"))
                if (r.get("cond") or "") == cond and (r.get("reply") or "").strip()]
        if len(rows) > k:
            rows = random.Random(a.seed).sample(rows, k)
        for r in rows:
            pool.append({"src": fname, "cond": cond,
                         "question": r.get("question") or r.get("probe") or "",
                         "reply": r["reply"]})
        print(f"  {fname}:{cond:<13} 取 {len(rows)}")

    random.Random(a.seed).shuffle(pool)
    if a.n < len(pool):
        pool = pool[:a.n]

    out = os.path.join(HERE, "coding_sheet_v2.csv")
    key = os.path.join(HERE, "coding_key_v2.csv")

    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reply",
                    "invoke_0_1", "behavior_A_B_C_D", "note"])
        for i, r in enumerate(pool, 1):
            w.writerow([i, r["question"], r["reply"], "", "", ""])

    with open(key, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "src", "cond", "regex_invoke", "regex_behavior"])
        for i, r in enumerate(pool, 1):
            w.writerow([i, r["src"], r["cond"], invoke(r["reply"]), code(r["reply"])])

    print(f"\n盲表 -> {out}（{len(pool)} 条）")
    print(f"密钥 -> {key}（编码完成前不要打开）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
