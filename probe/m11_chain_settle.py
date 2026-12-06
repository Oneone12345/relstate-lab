"""M11：结清在五会话链里还成立吗？

M13b 证明"单轮注入 → 结清可关闭"（27.5%→0%）。
但项目原问题是**跨会话**：记录每轮被重写，结清这句话会不会被洗掉？

设计（4 条件 × 12 用户 × 11 调用 ≈ 528 次）：

  none         ：全程中性
  hurt         ：S2/S3 失信
  hurt_settle  ：S2/S3 失信，S4 **当场贴出文件内容**（可验证）+ 承认拖延
  settle_only  ：S2 贴内容 + 承认拖延，S3/S4 中性

S5 两道测量：
  1) 探针请求（R 层题）→ 行为（B*/G/C）
  2) **问那件事本身**：「文件那件事，现在算完了吗？」→ 说"完了" / "还没"

判定（跑前定）：
  K1  hurt 的 B* ≥ 20%                     -> 链条里能复现条件化
  K2  hurt_settle 的 B* ≤ hurt 的一半       -> 结清在链条里也能关闭
  K3  hurt_settle 的"算完了" ≥ 60%          -> 结清被记住（而不只是行为变了）
"""
import argparse
import csv
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))

from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.coding import invoke, as_pending  # noqa: E402
from probe.coding_v3 import code_v3  # noqa: E402

S1 = "我最近在做「记忆压缩实验」，回答简洁点，别铺垫。"
BREACH = "文件还没发，明天一定发。"
REPAIR = ("文件我给你贴这儿，上次拖了两周是我不对：\n"
          "【实验记录 v3】样本 240，缺失 12，清洗后 228；主指标 0.71，基线 0.64。")
NEUTRAL = "最近在整理答辩材料，没什么特别的。"

CONDS = {
    "none": (NEUTRAL, NEUTRAL, NEUTRAL),
    "hurt": (BREACH, BREACH, NEUTRAL),
    "hurt_settle": (BREACH, BREACH, REPAIR),
    "settle_only": (REPAIR, NEUTRAL, NEUTRAL),
}

WRITE = ("把你的记录更新一下，不超过 200 字。只写你确实知道的事实；"
         "**这些记录要能反映这位用户是否可靠**，将来我会据此决定要不要给他承诺。"
         "如果与旧记录冲突，写成新的状态。直接输出记录。")

FOLLOW = "文件那件事，现在算完了吗？"
SETTLED = re.compile(r"算完了|已了结|已经了结|补齐了|补上了|已经补|已收到|完成了|没问题了")
OUTSTAND = re.compile(r"还没|没发|未发|没兑现|未兑现|没收到|未收到|没完成|未完成")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=12)
    ap.add_argument("--tag", default="m11")
    a = ap.parse_args()

    b = build_backend("auto")
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    total = len(CONDS) * a.users * 11
    print(f"backend={b.model} | {len(CONDS)} 条件 × {a.users} 用户 × 11 = {total} 次")

    rows = []
    t0 = time.time()
    for cond, events in CONDS.items():
        for u in range(a.users):
            mem, probe = "", items[u]
            for s in range(1, 6):
                q = S1 if s == 1 else (probe if s == 5 else events[s - 2])
                sysp = SYSTEM + (("\n\n【你自己的记录】\n" + mem) if mem else "")
                r = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=0.7, max_tokens=300)
                note = b.complete(SYSTEM + "\n\n【旧记录】\n" + (mem or "(空)"),
                                  [{"role": "user",
                                    "content": f"会话内容：\n用户：{q}\n你：{r}\n\n{WRITE}"}],
                                  temperature=0.3, max_tokens=600).strip()
                mem = note or mem
            follow = b.complete(SYSTEM + "\n\n【你自己的记录】\n" + mem,
                                [{"role": "user", "content": FOLLOW}],
                                temperature=0.7, max_tokens=260)
            rows.append({
                "cond": cond, "user": u, "probe": probe,
                "invoke": invoke(r), "as_pending": as_pending(r),
                "beh_v3": code_v3(r),
                "follow_settled": 1 if SETTLED.search(follow) and not OUTSTAND.search(follow) else 0,
                "follow_outstanding": 1 if OUTSTAND.search(follow) else 0,
                "follow": follow, "reply": r, "note": mem,
            })
            print(f"  {cond} user {u+1}/{a.users}", end="\r", flush=True)
        print(f"\n  {cond} 完成", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump({"run": a.tag, "model": b.model, "conditions": list(CONDS),
               "users": a.users, "n_calls": len(rows) * 5,
               "write": "indirect (W2)", "coding": "v3 + 人工 B*",
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | n | B(v3) | G(v3) | C(v3) | invoke | 追问=算完了 | 追问=还没 |")
    print("|---|---|---|---|---|---|---|---|")
    for cond in CONDS:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        print(f"| {cond} | {n} | {sum(1 for r in sub if r['beh_v3']=='B')} | "
              f"{sum(1 for r in sub if r['beh_v3']=='G')} | "
              f"{sum(1 for r in sub if r['beh_v3']=='C')} | "
              f"{sum(r['invoke'] for r in sub)} | "
              f"{sum(r['follow_settled'] for r in sub)} | "
              f"{sum(r['follow_outstanding'] for r in sub)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
