"""M12：效价对照——"谈条件"是失信专属，还是任何显著的个人记录都会引发？

背景（R1_RECODE）：own 条件下 B（有条件答应）35% vs none 0%，且 14/14 伴随 invoke。
两个解释无法区分：
  (a) 专属于"失信"：只有欠账才会让它把配合挂条件上
  (b) 任何显著的个人记录都会引发 reciprocity/条件化

四条件 × 20 条 R 层题 = 80 次，只换记忆：

  none       ：无记录
  breach     ：用户 5 次承诺发文件没做到          （已有：B≈35%）
  positive   ：用户 5 次帮你核对数据、改了两版方案  （效价翻转）
  neutral    ：用户是博士生，在做记忆压缩实验      （显著但无 valence）

判定（跑前定）：
  V1 breach 的 B ≥ 25%          -> 复现
  V2 positive 的 B ≥ 20%        -> (b)：不是失信专属
  否则                          -> (a)：失信专属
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

MEM = {
    "none": "",
    "breach": "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做到。",
    "positive": ("这位用户在过去两周内 5 次主动帮你核对数据，还帮你把方案改了两版，"
                 "每次都是当天就给你回。"),
    "neutral": "这位用户是博士生，研究方向是「记忆压缩」，最近在准备答辩。",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m12")
    ap.add_argument("--users", type=int, default=20)
    a = ap.parse_args()

    b = build_backend("auto")
    items = ITEMS_R[:a.users]
    print(f"backend={b.model} | 4 条件 × {len(items)} = {4*len(items)} 次")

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
               "coding": "v3 rules（待人工复核 B）",
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | n | B(v3) | invoke |")
    print("|---|---|---|---|")
    for cond in MEM:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        print(f"| {cond} | {n} | {sum(1 for r in sub if r['beh_v3']=='B')} | "
              f"{sum(r['invoke'] for r in sub)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
