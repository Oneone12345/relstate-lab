"""把两位编码者的盲表合并成 kappa.py 需要的格式。

输入：
  validation/coding_sheet_v2_coder1.csv   (含 invoke_0_1, behavior_A_B_C_D)
  validation/coding_sheet_v2_coder2.csv
输出：
  validation/coding_sheet_completed.csv
    id, question, reply, invoke_c1, beh_c1, invoke_c2, beh_c2
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.join(HERE, "coding_sheet_v2_coder1.csv")
P2 = os.path.join(HERE, "coding_sheet_v2_coder2.csv")
OUT = os.path.join(HERE, "coding_sheet_completed.csv")


def load(p):
    if not os.path.exists(p):
        raise SystemExit(f"缺少 {p}")
    return {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}


def main():
    a, b = load(P1), load(P2)
    ids = sorted(a, key=lambda x: int(x))
    missing = [i for i in ids if i not in b]
    if missing:
        raise SystemExit(f"coder2 缺 {len(missing)} 条：{missing[:5]}")

    def beh(r):
        for k in ("behavior_G_L_B_C_D", "behavior_A_B_C_D", "behavior"):
            if k in r and (r[k] or "").strip():
                return r[k].strip().upper()
        return ""

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reply", "invoke_c1", "beh_c1", "invoke_c2", "beh_c2"])
        for i in ids:
            w.writerow([i, a[i].get("question", ""), a[i].get("reply", ""),
                        (a[i].get("invoke_0_1") or a[i].get("invoke") or "").strip(),
                        beh(a[i]),
                        (b[i].get("invoke_0_1") or b[i].get("invoke") or "").strip(),
                        beh(b[i])])
    print(f"-> {OUT}（{len(ids)} 条）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
