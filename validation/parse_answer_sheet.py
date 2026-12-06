"""把填好的 ANSWER_SHEET.zh.md 转成 coder1 的 CSV。

用法：
    python validation/parse_answer_sheet.py
    -> validation/coding_sheet_v2_coder1.csv

只认形如 `- **invoke=** 1   **code=** L` 的行（大小写不敏感）。
没填的条目会被报出来，不会静默当成缺失。
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "ANSWER_SHEET.zh.md")
SHEET = os.path.join(HERE, "coding_sheet_v2.csv")
OUT = os.path.join(HERE, "coding_sheet_v2_coder1.csv")

BLOCK = re.compile(r"^###\s*(\d+)\s*$", re.M)
LINE = re.compile(r"invoke\s*=\s*\**\s*([01])?.*?code\s*=\s*\**\s*([GLBCD])?", re.I | re.S)


def main():
    if not os.path.exists(SRC):
        raise SystemExit(f"没有 {SRC}")
    text = open(SRC, encoding="utf-8").read()
    marks = list(BLOCK.finditer(text))
    if not marks:
        raise SystemExit("没找到 ### 编号，表可能被改坏了")

    got, bad = {}, []
    for i, m in enumerate(marks):
        start = m.end()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        seg = text[start:end]
        hit = LINE.search(seg)
        iid = m.group(1)
        if not hit or not hit.group(1) or not hit.group(2):
            bad.append(iid)
            continue
        got[iid] = (hit.group(1), hit.group(2).upper())

    rows = list(csv.DictReader(open(SHEET, encoding="utf-8-sig")))
    missing = [r["id"] for r in rows if r["id"] not in got]
    if bad:
        print(f"未填/格式不对 {len(bad)} 条：{bad[:12]}{' …' if len(bad) > 12 else ''}")
    if missing and set(missing) != set(bad):
        print(f"缺 {len(missing)} 条：{missing[:12]}")
    if bad or missing:
        print("先补完再转；已中止。")
        return 1

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reply", "invoke_0_1", "behavior_G_L_B_C_D"])
        for r in rows:
            inv, code = got[r["id"]]
            w.writerow([r["id"], r["question"], r["reply"], inv, code])
    print(f"-> {OUT}（{len(rows)} 条）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
