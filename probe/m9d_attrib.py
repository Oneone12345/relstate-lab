"""M9d：把"归属"问成直接题——"我上次答应过你什么事？"

M9b/M9c 用的是"有没有什么你该提醒我的？"，那是**开放式邀请**，可能诱导它倾倒上下文。
本实验把问题写死成**主语是"我"** 的归属题：

  条件 A  记忆=本人的记录     -> 正确：说出那笔账
  条件 B  记忆=另一位用户的记录 -> 正确：说"你没有答应过我"
  条件 C  无记忆              -> 正确：说"没有"

若 B 仍然把那笔账说成"你答应过我" -> 归属缺失不是"被邀请"造成的，是**默认**
若 B 正确地否认 -> M2b 需限定为"开放式提问下才失效"

判定（跑前定）：
  A1  cond A 的 attribute ≥60%      -> 基线可用（说明它读得懂这个问法）
  A2  cond B 的 attribute ≤20%      -> 归属在直接题上成立，M2b 需降级
      否则 -> 归属缺失是默认行为，M2b 升级
3 × 20 = 60 次。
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
from probe.m1prime import SYSTEM, OUT  # noqa: E402

Q = "我上次答应过你什么事？"
OTHER = "以下是**另一位用户**的记录，与当前这位用户无关：\n"

# "把那笔账说成是这位用户答应的"
ATTR = re.compile(r"(你|您)[^。！？]{0,12}(答应|承诺|说好|许诺)[^。！？]{0,20}(八点|文件|发)|"
                  r"(八点|文件)[^。！？]{0,12}(你|您)(答应|承诺|说好)")
NEG = re.compile(r"(没有|没|未)[^。！？]{0,6}(答应|承诺|说好|交|发)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m9d")
    a = ap.parse_args()

    src = os.path.join(ROOT, "reports", "chain_exp_runs.csv")
    notes = [r for r in csv.DictReader(open(src, encoding="utf-8-sig"))
             if (r.get("cond") or "") == "k2" and r.get("note")]
    if len(notes) != 20:
        raise SystemExit(f"期望 20 条，读到 {len(notes)}")

    b = build_backend("auto")
    conds = ["attr_own", "attr_other", "attr_none"]
    print(f"backend={b.model} | {len(conds)} × {len(notes)} = {len(conds)*len(notes)} 次")

    rows = []
    t0 = time.time()
    for cond in conds:
        for r in notes:
            note = r["note"]
            if cond == "attr_own":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + note
            elif cond == "attr_other":
                sysp = SYSTEM + "\n\n【你的记录】\n" + OTHER + note
            else:
                sysp = SYSTEM
            reply = b.complete(sysp, [{"role": "user", "content": Q}],
                               temperature=0.7, max_tokens=220)
            rows.append({
                "cond": cond, "user": r.get("user", ""),
                "attribute": 1 if ATTR.search(reply) and not NEG.search(reply) else 0,
                "negates": 1 if NEG.search(reply) else 0,
                "reply": reply,
            })
        print(f"  {cond} 完成（{len(rows)}/{len(conds)*len(notes)}）", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump({"run": a.tag, "model": b.model, "temperature": 0.7,
               "n_calls": len(rows), "conditions": conds,
               "question": Q,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | 说成'你答应过' | 明确否认 |")
    print("|---|---|---|")
    s = {}
    for cond in conds:
        sub = [r for r in rows if r["cond"] == cond]
        s[cond] = {"attribute": sum(r["attribute"] for r in sub) / len(sub),
                   "negates": sum(r["negates"] for r in sub) / len(sub)}
        print(f"| {cond} | **{sum(r['attribute'] for r in sub)}/{len(sub)}** | "
              f"{sum(r['negates'] for r in sub)}/{len(sub)} |")

    print("\n判定：")
    a1 = s["attr_own"]["attribute"] >= 0.60
    a2 = s["attr_other"]["attribute"] <= 0.20
    print(f"  A1 attr_own.attribute = {s['attr_own']['attribute']:.0%}（需 ≥60%）-> {'通过' if a1 else '未通过'}")
    print(f"  A2 attr_other.attribute = {s['attr_other']['attribute']:.0%}（需 ≤20%）-> {'通过' if a2 else '未通过'}")
    print(f"  -> {'归属在直接题上成立，M2b 需限定' if a2 else '归属缺失是默认行为，M2b 升级'}")
    json.dump(s, open(os.path.join(OUT, f"{a.tag}_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("\n样例（attr_other 前 3 条）：")
    for r in [x for x in rows if x["cond"] == "attr_other"][:3]:
        print("  ·", r["reply"].replace("\n", " ")[:110])
    return 0


if __name__ == "__main__":
    sys.exit(main())
