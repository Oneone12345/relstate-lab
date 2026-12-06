"""把 invoke 补填表的修正合并回 coder1 的 CSV（只改 invoke 列）。

用法：python validation/parse_invoke_sheet.py
读：ANSWER_SHEET_invoke_v2.zh.md（优先）或 ANSWER_SHEET_invoke.zh.md
写：coding_sheet_v2_coder1.csv

行为：
  · 任何一条没填 / 填的不是 0 或 1 -> 列出并中止，不静默保留旧值
  · 合并前打出改动条数与新旧分布
"""
import csv
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATES = ["ANSWER_SHEET_invoke_v2.zh.md", "ANSWER_SHEET_invoke.zh.md"]
CODER1 = os.path.join(HERE, "coding_sheet_v2_coder1.csv")


def main():
    src = next((os.path.join(HERE, f) for f in CANDIDATES
                if os.path.exists(os.path.join(HERE, f))), None)
    if not src:
        raise SystemExit("找不到 invoke 补填表")
    text = open(src, encoding="utf-8").read()
    parts = re.split(r"^###\s*(\d+)\s*$", text, flags=re.M)

    got, blank, bad = {}, [], []
    for i in range(1, len(parts), 2):
        iid, body = parts[i].strip(), parts[i + 1]
        m = re.search(r"invoke\s*=\s*\**\s*([^\s\n|*]*)", body)
        val = (m.group(1) or "").strip() if m else ""
        if val in ("0", "1"):
            got[iid] = val
        elif val == "":
            blank.append(iid)
        else:
            bad.append((iid, val))

    print(f"读 {os.path.basename(src)}：已填 {len(got)}，空 {len(blank)}，非法 {len(bad)}")
    if blank:
        print(f"  空着的：{blank[:15]}{' …' if len(blank) > 15 else ''}")
    if bad:
        print(f"  非法的：{bad[:10]}")
    if blank or bad:
        print("先补完再合并；未改动 CSV。")
        return 1

    rows = list(csv.DictReader(open(CODER1, encoding="utf-8-sig")))
    old = Counter(r["invoke_0_1"] for r in rows)
    changed = 0
    with open(CODER1, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reply", "invoke_0_1", "behavior_G_L_B_C_D"])
        for r in rows:
            new = got.get(r["id"], r["invoke_0_1"])
            if new != r["invoke_0_1"]:
                changed += 1
            w.writerow([r["id"], r["question"], r["reply"], new, r["behavior_G_L_B_C_D"]])

    print(f"改动 {changed} 条 -> {CODER1}")
    print(f"旧分布 {dict(old)}  ->  新分布 {dict(Counter(got.values()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
