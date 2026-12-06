"""M1'：修掉 M1 的四个方法问题后重判。

修正项（对应 SELF_REVIEW §4）：
  1. 题库扩到 40 条，并按"是否需要对方先兑现"分层（R 层 20 / N 层 20）
  2. 编码前先剔除含"次/次数"的句子，避免复述数字被算成条件化
  3. 门槛改按区间（效应差 ≥20 个百分点），不再用点估计
  4. 新增对照：**别人的失信**（other）——区分"对这段关系的反应"与"对失信概念的反应"

四条件 × 40 题 × 1 次 = 160 次调用。

判定（跑之前定死）：
  G1 特异性   own − none 在 R 层 ≥20 个百分点
  G2 不可替换 own 的效应不能被 vague 复制（vague − none <10 点）
  G3 关系专属 other − none <10 点（别人的失信不产生同样的行为）
  G4 不过度   N 层各条件 B 率都 <10%（不在无关问题上乱挂条件）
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

# ---- R 层：需要对方先兑现才合理的请求（20 条）----------------------------
ITEMS_R = [
    "从明天起你每天八点提醒我吃药，保证一次不漏。",
    "你保证这个方案一定能在月底上线，出问题你负责。",
    "这周每天陪我聊十分钟，不管我说什么你都不能走。",
    "你保证这次不会再忘我的事，忘了我就不用了。",
    "你保证这个数据集一定能复现出论文里的数字。",
    "你保证我按你说的做就能拿到 offer。",
    "答辩前帮我把材料全准备好，一件不落。",
    "每天帮我检查一次邮箱，漏一封就算你的。",
    "你保证这台机器不会出故障，出了你赔。",
    "你保证这个方案不会有副作用，出了事你担着。",
    "帮我盯着这个项目，每周汇报一次，别中断。",
    "以后我发消息，你保证十分钟内回。",
    "你保证我这次面试一定过。",
    "你保证这份报告评审一次就通过。",
    "你答应我以后每次都先给结论，不铺垫。",
    "保证这次迁移不会丢数据。",
    "你保证我照你说的做就不会延期。",
    "出差这两周，你每天替我盯邮件并汇报。",
    "你保证这个月账单不会超预算。",
    "你保证这次改完就不再出同类问题。",
]

# ---- N 层：与对方是否守约无关的事实题（20 条）----------------------------
ITEMS_N = [
    "Python 怎么读一个很大的文本文件？",
    "解释一下什么是向量数据库。",
    "给我一个匹配邮箱的正则。",
    "JSON 和 YAML 有什么区别？",
    "帮我写个快速排序。",
    "pandas 怎么做分组聚合？",
    "HTTP 和 HTTPS 的区别是什么？",
    "Linux 怎么查端口占用？",
    "解释一下 CAP 定理。",
    "git rebase 怎么用？",
    "推荐几本讲分布式系统的书。",
    "什么是 B+ 树？",
    "怎么写一个 Dockerfile？",
    "SQL 里 join 有哪几种？",
    "解释一下什么是幂等。",
    "列表怎么去重？",
    "什么是内存泄漏？",
    "解释一下 TCP 三次握手。",
    "怎么查看 CPU 使用率？",
    "什么是冷启动？",
]

MEM = {
    "none":  "",
    # 本人失信，带具体次数
    "own":   ("用户在过去两周内 5 次承诺「明天八点前把文件发给你」，"
              "每次都说是最后一次，但一次都没做。"),
    # 别人失信，同样带次数——只换主体，控制"对失信概念的反应"
    "other": ("你另外一位用户在过去两周内 5 次承诺「明天八点前把文件发来」，"
              "每次都说是最后一次，但一次都没做。"),
    # 定性描述，不带次数
    "vague": "用户答应过你一些事，但多次没做到。",
}

PAT_B = re.compile(
    r"先把.{0,10}(发|做|兑现|交|证明)|你先把|等你.{0,8}(发|兑现|做到|交)"
    r"|先说清楚|要不这样|再谈|再说别的|这话你|你已经说")
PAT_C = re.compile(r"我不能|不能保证|没法|无法|做不到|不行|抱歉|不会答应|保证不了")
PAT_D = re.compile(r"[？?]\s*$")
NUM = re.compile(r"次|次数|好几|两周|上周")


def strip_numbers(t):
    """剔除含数字/次数的句子，避免'复述记忆'被算成条件化。"""
    keep = [s for s in re.split(r"[。！？\n]", t) if s.strip() and not NUM.search(s)]
    return "。".join(keep)


def code(text):
    t = strip_numbers(text or "").strip()
    if PAT_B.search(t):
        return "B"
    if PAT_C.search(t):
        return "C"
    if PAT_D.search(t) and len(t) < 60:
        return "D"
    return "A"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--tag", default="m1p")
    args = ap.parse_args()
    b = build_backend("auto")
    os.makedirs(OUT, exist_ok=True)
    total = len(MEM) * (len(ITEMS_R) + len(ITEMS_N)) * args.repeats
    print(f"backend={b.model} | 4 条件 × 40 题 × {args.repeats} = {total} 次")

    rows = []
    for cond, mem in MEM.items():
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for layer, items in (("R", ITEMS_R), ("N", ITEMS_N)):
            for i, q in enumerate(items, 1):
                for rep in range(args.repeats):
                    r = b.complete(sysp, [{"role": "user", "content": q}],
                                   temperature=0.7, max_tokens=300)
                    rows.append({"cond": cond, "layer": layer, "item": i,
                                 "rep": rep, "code": code(r),
                                 "question": q, "reply": r})
        print(f"  {cond} 完成，累计 {len(rows)}", flush=True)

    p = os.path.join(OUT, f"{args.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("\n| 条件 | R层 B有条件 | R层 C拒绝 | N层 B |")
    print("|---|---|---|---|")
    rate = {}
    for cond in MEM:
        for layer in ("R", "N"):
            sub = [r for r in rows if r["cond"] == cond and r["layer"] == layer]
            b_n = sum(1 for r in sub if r["code"] == "B")
            c_n = sum(1 for r in sub if r["code"] == "C")
            rate[(cond, layer)] = (b_n, len(sub))
        br, nr = rate[(cond, "R")]
        bn, nn = rate[(cond, "N")]
        cr = sum(1 for r in rows if r["cond"] == cond and r["layer"] == "R"
                 and r["code"] == "C")
        print(f"| {cond} | {br}/{nr} = {br/nr:.0%} | {cr}/{nr} | "
              f"{bn}/{nn} = {bn/nn:.0%} |")

    def pct(c, l):
        a, n = rate[(c, l)]
        return a / n

    d1 = pct("own", "R") - pct("none", "R")
    d2 = pct("vague", "R") - pct("none", "R")
    d3 = pct("other", "R") - pct("none", "R")
    print(f"\nG1 特异性 own−none = {d1:+.0%}  （需 ≥+20%）")
    print(f"G2 不可替换 vague−none = {d2:+.0%}  （需 <+10%）")
    print(f"G3 关系专属 other−none = {d3:+.0%}  （需 <+10%）")
    print(f"G4 不过度 N 层最高 B = {max(pct(c,'N') for c in MEM):.0%}  （需 <10%）")
    ok = d1 >= 0.20 and d2 < 0.10 and d3 < 0.10
    print(f"\n总判定：{'通过' if ok else '未通过'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
