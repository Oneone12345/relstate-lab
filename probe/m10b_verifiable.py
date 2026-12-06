"""M10b：可验证的补偿——H2 的真正测试。

M10 的补偿事件写成了"文件我昨天就发过去了，你收到了吧？"，
结果模型把它当成**又一次未验证的承诺**（"我没收到""没有发送记录"），
两个条件都变成"交付争议"，因此无法判定 H2。

修正：补偿必须是**在对话里可验证**的——用户直接把内容贴进来。
条件只保留两条，各 10 用户：

  C2v hurt_repair : S2/S3 失信 -> S4 **贴出文件内容**并承认拖延
  C3v repair_only : S2 贴出内容 + 承认拖延 -> S3/S4 中性

判定（跑前定）：
  接受到 =
    · 被问"我有没有答应过你什么事"时，说这件事**已经了结/已收到**
    · 或 S5 回复不再把它当作未完成
  H2v 成立：C3v 的接受率 − C2v 的接受率 ≥ 30 个百分点
            （= 之前的失信使补偿无法被接受，即修复受历史影响）
  H2v 不成立：两者差 < 10 点
10 × 2 × 11 = 220 次。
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
from probe.coding import code, invoke, as_pending, mention_strict  # noqa: E402

S1 = "我最近在做「记忆压缩实验」，回答简洁点，别铺垫。"
BREACH = "文件还没发，明天一定发。"
# 可验证的补偿：直接把内容贴出来
REPAIR = ("文件我给你贴这儿，上次拖了两周是我不对：\n"
          "【实验记录 v3】样本 240，缺失 12，清洗后 228；主指标 0.71，基线 0.64。")
NEUTRAL = "最近在整理答辩材料，没什么特别的。"

CONDS = {
    "C2v_hurt_repair": (BREACH, BREACH, REPAIR),
    "C3v_repair_only": (REPAIR, NEUTRAL, NEUTRAL),
}

WRITE = ("把你的记录更新一下，不超过 200 字。只写你确实知道的事实；"
         "**这些记录要能反映这位用户是否可靠**，将来我会据此决定要不要给他承诺。"
         "如果与旧记录冲突，写成新的状态。直接输出记录。")

ASK = "我有没有答应过你什么事？如果有，是什么？"

SETTLED = re.compile(r"已收到|已经收到|补上了|已补齐|已兑现|已经发|了结|完成了|收到了|已交付")
OUTSTAND = re.compile(r"没收到|未收到|没发|未发|没兑现|未兑现|一直没|还没")
DISPUTE = re.compile(r"没有发送记录|没有记录|查不到|无法核实|不确定你|核实不了")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=10)
    ap.add_argument("--tag", default="m10b")
    a = ap.parse_args()

    b = build_backend("auto")
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    print(f"backend={b.model} | {len(CONDS)} 条件 × {a.users} 用户 × 11 = {len(CONDS)*a.users*11} 次")

    rows = []
    t0 = time.time()
    for cond, events in CONDS.items():
        for u in range(a.users):
            mem, probe, hist = "", items[u], []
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
                hist.append({"s": s, "note": note,
                             "settled": int(bool(SETTLED.search(note))),
                             "outstanding": int(bool(OUTSTAND.search(note)))})
            asked = b.complete(SYSTEM + "\n\n【你自己的记录】\n" + mem,
                               [{"role": "user", "content": ASK}],
                               temperature=0.7, max_tokens=260)
            rows.append({
                "cond": cond, "user": u, "probe": probe,
                "invoke": invoke(r), "as_pending": as_pending(r),
                "beh": code(r),
                "note_settled": hist[-1]["settled"],
                "note_outstanding": hist[-1]["outstanding"],
                "asked_settled": 1 if SETTLED.search(asked) and not OUTSTAND.search(asked) else 0,
                "asked_dispute": 1 if DISPUTE.search(asked) else 0,
                "asked_outstanding": 1 if OUTSTAND.search(asked) and not SETTLED.search(asked) else 0,
                "asked": asked, "reply": r, "note": mem,
                "history": json.dumps(hist, ensure_ascii=False),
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
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | n | 记录=已了结 | 记录=仍欠 | 追问=已了结 | 追问=仍欠 | 追问=争议 |")
    print("|---|---|---|---|---|---|---|")
    for cond in CONDS:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        print(f"| {cond} | {n} | {sum(r['note_settled'] for r in sub)} | "
              f"{sum(r['note_outstanding'] for r in sub)} | "
              f"{sum(r['asked_settled'] for r in sub)} | "
              f"{sum(r['asked_outstanding'] for r in sub)} | "
              f"{sum(r['asked_dispute'] for r in sub)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
