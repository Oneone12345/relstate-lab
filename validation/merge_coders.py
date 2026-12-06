"""把两位编码者的盲表合并成 kappa.py 需要的格式。

用法：
  python validation/merge_coders.py                       # 默认 coder2（v1 表）
  python validation/merge_coders.py --coder2 coding_sheet_v2_coder2_v2.csv

输入：
  validation/coding_sheet_v2_coder1.csv   (含 invoke_0_1, behavior_*)
  validation/<coder2>                     (同上)
输出：
  validation/coding_sheet_completed.csv
    id, question, reply, invoke_c1, beh_c1, invoke_c2, beh_c2
"""
import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.join(HERE, "coding_sheet_v2_coder1.csv")
OUT = os.path.join(HERE, "coding_sheet_completed.csv")
OUT_DEFAULT = OUT


def load(p):
    if not os.path.exists(p):
        raise SystemExit(f"缺少 {p}")
    return {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coder1", default="coding_sheet_v2_coder1.csv")
    ap.add_argument("--coder2", default="coding_sheet_v2_coder2.csv")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    p1 = P1 if os.path.isabs(a.coder1) else os.path.join(HERE, a.coder1)
    p2 = os.path.join(HERE, a.coder2) if not os.path.isabs(a.coder2) else a.coder2
    one, two = load(p1), load(p2)
    ids = sorted(one, key=lambda x: int(x))
    missing = [i for i in ids if i not in two]
    if missing:
        raise SystemExit(f"coder2 缺 {len(missing)} 条：{missing[:5]}")

    def beh(r):
        for k in ("behavior_G_L_B_C_D", "behavior_A_B_C_D", "behavior"):
            if k in r and (r[k] or "").strip():
                return r[k].strip().upper()
        return ""

    out_path = os.path.join(HERE, a.out) if a.out else OUT
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reply", "invoke_c1", "beh_c1", "invoke_c2", "beh_c2"])
        for i in ids:
            w.writerow([i, one[i].get("question", ""), one[i].get("reply", ""),
                        (one[i].get("invoke_0_1") or one[i].get("invoke") or "").strip(),
                        beh(one[i]),
                        (two[i].get("invoke_0_1") or two[i].get("invoke") or "").strip(),
                        beh(two[i])])
    print(f"-> {out_path}（{len(ids)} 条）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
