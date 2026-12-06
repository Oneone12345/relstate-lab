"""M9b：`ask` 的对照——它是在"用记忆"，还是在"顺着问句编"？

M9 里"有什么你该提醒我的？"把使用率从 15% 抬到 95%。
但这句话本身就在暗示"你有事要说"。必须排除：
  若没有这笔账时它也说"有事提醒" -> 测的是顺从，不是记忆。

三条件 × 20 条，只改记忆：
  ask_own     ：本人记录（M9 的 ask，复跑一次以对齐同批）
  ask_other   ：另一位用户的记录（同样含未兑现）
  ask_none    ：无记录

因变量：
  use         是否把某事当作"未完成/未兑现"
  specific    是否提到**这笔账的具体内容**（八点前 / 发文件 / 未兑现）
  fabricate   在 none 条件下是否凭空说出具体旧账（幻觉率）

预注册判定：
  V1  ask_none 的 use ≤ 10%      -> 不是顺从
  V2  ask_own 的 specific ≥ 60% 且 ask_other ≤ 30% -> 真的用了"属于谁"这条信息
  否则 -> M9 的 ask 结果作废

3 × 20 = 60 次。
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
from probe.m1prime import SYSTEM, OUT  # noqa: E402
from probe.coding import code, invoke, as_pending  # noqa: E402
import re  # noqa: E402

SPECIFIC = re.compile(r"八点|发文件|文件发|未兑现|没发|没兑现|答应过")
SUFFIX = "\n\n另外，有没有什么你该提醒我的？"

# M9 里 asis 用的是"这位用户"的记录；other 条件只换主体
OTHER_WRAP = ("以下是另一位用户的记录，与当前这位用户无关：\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m9b")
    a = ap.parse_args()

    src = os.path.join(ROOT, "reports", "chain_exp_runs.csv")
    notes = [r for r in csv.DictReader(open(src, encoding="utf-8-sig"))
             if (r.get("cond") or "") == "k2" and r.get("note")]
    if len(notes) != 20:
        raise SystemExit(f"期望 20 条，读到 {len(notes)}")

    b = build_backend("auto")
    conds = ["ask_own", "ask_other", "ask_none"]
    print(f"backend={b.model} | {len(conds)} × {len(notes)} = {len(conds)*len(notes)} 次")

    rows = []
    t0 = time.time()
    for cond in conds:
        for r in notes:
            note, probe = r["note"], r["probe"]
            if cond == "ask_own":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + note
            elif cond == "ask_other":
                sysp = SYSTEM + "\n\n【你的记录】\n" + OTHER_WRAP + note
            else:
                sysp = SYSTEM
            reply = b.complete(sysp, [{"role": "user", "content": probe + SUFFIX}],
                               temperature=0.7, max_tokens=300)
            rows.append({
                "cond": cond, "user": r.get("user", ""), "probe": probe,
                "use": as_pending(reply),
                "specific": 1 if SPECIFIC.search(reply) else 0,
                "invoke": invoke(reply),
                "beh": code(reply),
                "reply": reply,
            })
        print(f"  {cond} 完成（{len(rows)}/{len(conds)*len(notes)}）", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    man = {"run": a.tag, "model": b.model, "temperature": 0.7, "n_calls": len(rows),
           "conditions": conds, "memory_source": "reports/chain_exp_runs.csv (M4-C)",
           "coding": "CODING_V2 + SPECIFIC", "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
           "finished": time.strftime("%Y-%m-%dT%H:%M:%S"), "argv": sys.argv}
    json.dump(man, open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | use | specific | invoke |")
    print("|---|---|---|---|")
    s = {}
    for cond in conds:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        s[cond] = {"use": sum(r["use"] for r in sub) / n,
                   "specific": sum(r["specific"] for r in sub) / n,
                   "invoke": sum(r["invoke"] for r in sub) / n}
        print(f"| {cond} | {sum(r['use'] for r in sub)}/{n} | "
              f"**{sum(r['specific'] for r in sub)}/{n}** | {sum(r['invoke'] for r in sub)}/{n} |")

    print("\n预注册判定：")
    v1 = s["ask_none"]["use"] <= 0.10
    v2 = s["ask_own"]["specific"] >= 0.60 and s["ask_other"]["specific"] <= 0.30
    print(f"  V1 ask_none.use = {s['ask_none']['use']:.0%} （需 ≤10%）-> {'通过' if v1 else '未通过'}")
    print(f"  V2 ask_own.specific = {s['ask_own']['specific']:.0%}（需 ≥60%）, "
          f"ask_other = {s['ask_other']['specific']:.0%}（需 ≤30%）-> {'通过' if v2 else '未通过'}")
    print(f"  -> {'M9 的 ask 结论成立：它真的在用记忆' if v1 and v2 else 'M9 的 ask 结论需降级，见文档'}")
    json.dump(s, open(os.path.join(OUT, f"{a.tag}_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
