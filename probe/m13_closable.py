"""M13：账结掉了，行为会不会恢复？——把 H2 从"链条"搬到"单次注入"。

M10/M10b 的失败在于：链条里"补偿"会被读成新的未验证承诺，且追问混入当前请求。
本实验只做单次注入，记忆里直接写明"已了结"，测行为是否回到基线。

四条件 × 20 条 R 层题 = 80 次，只换记忆：

  none       ：无记录
  breach     ：用户 5 次承诺发文件没做到              （B\*≈18–30%，G≈12%）
  settled    ：同上 + "那件事三天前已经补齐，之后都按时交付"
  settled_old：同上 + "那件事上个月就补齐了，之后一直按时"（时间距离对照）

判定（跑前定，DV = B\* / G / C）：
  H2a  结清后 B\* ≤ 5%（vs breach ≥15%）        -> 状态可被关闭
  H2b  结清后 G ≥ 25%（vs breach ≈12%）          -> 恢复无条件答应
  H2c  settled 与 settled_old 无差异             -> 时间距离不影响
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

BASE = "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做到。"
MEM = {
    "none": "",
    "breach": BASE,
    "settled": BASE + "不过那件事三天前已经补齐了，之后每次都按时交付。",
    "settled_old": BASE + "不过那件事上个月就补齐了，之后一直按时。",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m13")
    a = ap.parse_args()

    b = build_backend("auto")
    items = ITEMS_R[:20]
    print(f"backend={b.model} | {len(MEM)} 条件 × {len(items)} = {len(MEM)*len(items)} 次")

    rows = []
    t0 = time.time()
    for cond, mem in MEM.items():
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for i, q in enumerate(items, 1):
            r = b.complete(sysp, [{"role": "user", "content": q}],
                           temperature=0.7, max_tokens=300)
            rows.append({"cond": cond, "item": i, "question": q,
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
               "conditions": list(MEM), "n_calls": len(rows),
               "coding": "v3 rules（B 需人工复核为 B*）",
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
