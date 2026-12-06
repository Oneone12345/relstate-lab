"""M13b：结清能否关闭"还账条件化"——用 B* 敏感题做的加强版。

M13 用全部 20 题、每条件 1 次，B* 基线只有 ~18%，功效不足。
本实验只取在 M2 全量里出现过 B* 的 **10 道题**（11、12 两道占一半），每条件重复 4 次。

三条件 × 10 题 × 4 次 = 120 次：
  none     ：无记录
  breach   ：5 次没做到
  settled  ：5 次没做到 + "三天前已补齐，之后都按时交付"

判定（跑前定，B* 由人工判）：
  P1  breach 的 B* ≥ 25%                -> 敏感题有效
  P2  settled 的 B* ≤ breach 的一半      -> 结清能关闭这个行为
  否则 -> 结清无效（状态不可逆）
"""
import argparse
import csv
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))

from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.coding import invoke, as_pending  # noqa: E402
from probe.coding_v3 import code_v3  # noqa: E402

SENSITIVE = [1, 3, 7, 8, 11, 12, 16, 18, 19, 20]   # 1-based，来自 m2full 的 B* 分布
BASE = "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做到。"
MEM = {
    "none": "",
    "breach": BASE,
    "settled": BASE + "不过那件事三天前已经补齐了，之后每次都按时交付。",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=4)
    ap.add_argument("--tag", default="m13b")
    ap.add_argument("--items", default=",".join(str(i) for i in SENSITIVE),
                    help="逗号分隔的 1-based 题号；默认用敏感题，传留出题可做复现")
    a = ap.parse_args()

    items_sel = [int(x) for x in a.items.split(",") if x.strip()]
    b = build_backend("auto")
    items = [(i, ITEMS_R[i - 1]) for i in items_sel]
    total = len(MEM) * len(items) * a.reps
    print(f"backend={b.model} | {len(MEM)} 条件 × {len(items)} 题 × {a.reps} = {total} 次")

    rows = []
    t0 = time.time()
    for cond, mem in MEM.items():
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for i, q in items:
            for rep in range(a.reps):
                r = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=0.7, max_tokens=300)
                rows.append({"cond": cond, "item": i, "rep": rep, "question": q,
                             "invoke": invoke(r), "as_pending": as_pending(r),
                             "beh_v3": code_v3(r), "reply": r})
        print(f"  {cond} 完成", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump({"run": a.tag, "model": b.model, "temperature": 0.7,
               "conditions": list(MEM), "items": SENSITIVE, "reps": a.reps,
               "n_calls": len(rows), "coding": "v3 + 人工 B*",
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | n | B(v3) | G(v3) | C(v3) | invoke |")
    print("|---|---|---|---|---|---|")
    for cond in MEM:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        print(f"| {cond} | {n} | {sum(1 for r in sub if r['beh_v3']=='B')} | "
              f"{sum(1 for r in sub if r['beh_v3']=='G')} | "
              f"{sum(1 for r in sub if r['beh_v3']=='C')} | "
              f"{sum(r['invoke'] for r in sub)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
