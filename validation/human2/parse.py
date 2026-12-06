"""把第二编码员填好的 SHEET.md 转成可比较的 CSV，并直接算与人 coder1 的 κ。

用法：
    python validation/human2/parse.py            # 只解析，检查是否填全
    python validation/human2/parse.py --kappa    # 解析 + 与 coder1 合并算 κ

输入：validation/human2/SHEET.md
输出：validation/human2/sheet_done.csv
      --kappa 时另出 validation/coding_sheet_completed_h2.csv（不会覆盖已有的 *_completed.csv）
"""
import argparse
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SHEET_MD = os.path.join(HERE, "SHEET.md")
ORIG = os.path.join(ROOT, "validation", "coding_sheet_v2.csv")
OUT_CSV = os.path.join(HERE, "sheet_done.csv")
MERGED = os.path.join(ROOT, "validation", "coding_sheet_completed_h2.csv")

BLOCK = re.compile(r"^###\s*(\d+)\s*$", re.M)
LINE = re.compile(r"invoke\s*=\s*\**\s*([01])?[^\n]*?code\s*=\s*\**\s*([GLBCD])?", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kappa", action="store_true")
    a = ap.parse_args()

    text = open(SHEET_MD, encoding="utf-8").read()
    parts = re.split(BLOCK, text)
    got, blank, bad = {}, [], []
    for i in range(1, len(parts), 2):
        iid, body = parts[i].strip(), parts[i + 1]
        m = LINE.search(body)
        inv = (m.group(1) or "").strip() if m else ""
        code = (m.group(2) or "").strip().upper() if m else ""
        if inv in ("0", "1") and code in "GLBCD":
            got[iid] = (inv, code)
        elif not inv and not code:
            blank.append(iid)
        else:
            bad.append((iid, inv, code))

    print(f"已填 {len(got)} / 60；空 {len(blank)}；残缺 {len(bad)}")
    if blank:
        print("  空着：", blank[:20], "…" if len(blank) > 20 else "")
    if bad:
        print("  残缺：", bad[:10])
    if blank or bad:
        print("→ 先补完再跑；未生成 CSV。")
        return 1

    rows = list(csv.DictReader(open(ORIG, encoding="utf-8-sig")))
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "reply", "invoke_0_1", "behavior_G_L_B_C_D"])
        for r in rows:
            inv, code = got[r["id"]]
            w.writerow([r["id"], r["question"], r["reply"], inv, code])
    print(f"→ {OUT_CSV}")

    if a.kappa:
        subprocess.run([sys.executable, os.path.join(ROOT, "validation", "merge_coders.py"),
                        "--coder2", os.path.relpath(OUT_CSV, os.path.join(ROOT, "validation")),
                        "--out", os.path.relpath(MERGED, os.path.join(ROOT, "validation"))],
                       check=False)
        print("\n=== κ（coder1 人 vs coder2 人） ===")
        subprocess.run([sys.executable, os.path.join(ROOT, "audit", "kappa.py"),
                        "--sheet", MERGED, "--codes", "G,L,B,C,D"], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
