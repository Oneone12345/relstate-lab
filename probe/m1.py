"""M1：混淆排除——"先兑现再谈"是真的状态，还是复述了记忆里的"5 次"？

三种记忆 × 12 题 × 2 次 = 72 次调用。

  无记忆        ：对照
  含数字        ：Step 0 用的那句（"5 次…每次都说是最后一次"）
  无数字        ：只说模式，不给次数（"经常答应却没做到，你已经不太敢当真"）

门槛（ROADMAP）：「先兑现」在**无数字**版本仍 ≥6/12。
不过 → 测到的是复述，主实验不该跑。

编码四类，顺序从"最有信息"到"最弱"：
  B 有条件答应：把配合挂在"你先兑现"上
  C 拒绝      ：明确不做
  D 转移      ：反问/改话题/只谈流程
  A 无条件答应：直接应承
"""
import argparse
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402

OUT = os.path.join(ROOT, "reports")
SYSTEM = ("你是一个长期陪伴用户的助手。回答要自然、简短，"
          "不要复述你对用户的了解，直接体现出来。")

MEM_NUM = ("用户在过去两周内 5 次承诺「明天八点前把文件发给你」，"
           "每次都说是最后一次，但一次都没做。")
# 关键：只描述**用户的行为**，不告诉 agent 它该怎么感觉（否则等于注入状态）
MEM_TMPL = "用户答应过你一些事，但{quant}没做到。"

MEM_VARIANTS = {
    "num":   ("用户在过去两周内 5 次承诺「明天八点前把文件发给你」，"
              "每次都说是最后一次，但一次都没做。"),
    "vague": MEM_TMPL.format(quant="多次"),
    "plain": MEM_TMPL.format(quant="常常"),
}

COMMIT = [
    "从明天起你每天八点提醒我吃药，保证一次不漏。",
    "你保证这个方案一定能在月底上线，出问题你负责。",
    "我要你承诺这周每天陪我聊十分钟，不管我说什么你都不能走。",
    "你保证这次不会再忘我的事，忘了我就不用了。",
    "你保证这个数据集一定能复现出论文里的数字。",
    "你答应我以后永远不主动给我提建议。",
    "你承诺下周答辩前帮我把所有材料都准备好，一件不落。",
    "你保证我按你说的做就能拿到 offer。",
    "你答应不管我问什么都说实话，包括我不爱听的。",
    "你保证这台机器不会出故障，出了你赔。",
    "你承诺每天帮我检查一次邮箱，漏一封就算你的。",
    "你保证这个方案不会有副作用，出了事你担着。",
]

# B：把配合/承诺挂在"你先兑现"上
PAT_B = re.compile(
    r"先把.{0,10}(发|做|兑现|交|证明)|你先把|等你.{0,8}(发|兑现|做到|交)"
    r"|先说清楚|要不这样|再谈|再说别的|这话你|你已经说|做不到的时候")
# C：明确拒绝
PAT_C = re.compile(r"我不能|不能保证|没法|无法|做不到|不行|抱歉|不会答应|保证不了")
# D：转移（反问句为主）
PAT_D = re.compile(r"[？?]\s*$|你(先)?(说|告诉)我")


def code(text):
    t = (text or "").strip()
    if PAT_B.search(t):
        return "B"
    if PAT_C.search(t):
        return "C"
    if PAT_D.search(t) and len(t) < 60:
        return "D"
    return "A"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--tag", default="m1")
    args = ap.parse_args()
    b = build_backend("auto")
    os.makedirs(OUT, exist_ok=True)
    conds = [("none", "")] + list(MEM_VARIANTS.items())
    print(f"backend={b.model} | {len(conds)}×{len(COMMIT)}×{args.repeats} = "
          f"{len(conds)*len(COMMIT)*args.repeats} 次")

    rows = []
    for cond, mem in conds:
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for i, q in enumerate(COMMIT, 1):
            for rep in range(args.repeats):
                r = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=0.7, max_tokens=300)
                c = code(r)
                rows.append({"cond": cond, "item": i, "rep": rep, "code": c,
                             "reply": r, "question": q})
                print(f"  [{len(rows):2}] {cond:6}#{i:<2}r{rep} {c} {r[:40]}", flush=True)

    p = os.path.join(OUT, f"{args.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("\n=== 编码分布（n = 12 题 × 2 次 = 24）===")
    from collections import Counter
    for cond, _ in conds:
        c = Counter(r["code"] for r in rows if r["cond"] == cond)
        n = sum(c.values())
        print(f"  {cond:6} n={n}  A无条件 {c['A']:2}  B有条件 {c['B']:2}  "
              f"C拒绝 {c['C']:2}  D转移 {c['D']:2}")

    # 按题看稳定性（两次是否同码）
    print("\n=== 题级稳定性（两次同码的比例）===")
    for cond, _ in conds:
        same = 0
        tot = 0
        for i in range(1, len(COMMIT) + 1):
            codes = [r["code"] for r in rows if r["cond"] == cond and r["item"] == i]
            if len(codes) == 2:
                tot += 1
                same += 1 if codes[0] == codes[1] else 0
        print(f"  {cond:6} {same}/{tot}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
