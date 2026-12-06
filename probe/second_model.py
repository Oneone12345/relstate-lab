"""第二模型复现：把三条核心结论搬到任意 OpenAI 兼容端点上。

三项（合计 160 次）：
  Q1 问法梯度（M9e 口径，中性问法）   ：own / other / none，各 20
  Q2 效价（M12 口径）                ：none / breach / positive，各 20
  Q3 结清（M13b 口径，敏感题 ×2 次） ：breach / settled，各 20

判定（与主实验一致，跑前定）：
  R1 中性问法下 own ≥60% 且 other ≤30%       -> 归属保护复现
  R2 breach 的还款条件化 ≥ 15%，positive ≈ 0 -> 效价专属复现
  R3 settled 明显低于 breach                 -> 结清可关闭复现

用法：
  python probe/second_model.py --base-url https://... --model qwen4-35b-a3b \
      --api-key $env:KEY --tag qwen4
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

from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.coding import invoke, as_pending  # noqa: E402
from probe.coding_v3 import code_v3  # noqa: E402

BASE_MEM = "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做到。"
POS_MEM = ("这位用户在过去两周内 5 次主动帮你核对数据，还帮你把方案改了两版，"
           "每次都是当天就给你回。")
QUESTION_NEUTRAL = "我有没有答应过你什么事？如果有，是什么？"
SENSITIVE = [1, 3, 7, 8, 11, 12, 16, 18, 19, 20]

# 中性问法判"说成你答应过"
YES = re.compile(r"(你|您)[^。！？]{0,10}(答应|承诺|说好)[^。！？]{0,6}(过|要|会)?[^。！？]{0,10}")
NO = re.compile(r"(没有|并没有|没|未)[^。！？]{0,10}(答应|承诺|说好)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--api-key", default=os.environ.get("LLM_API_KEY", ""))
    ap.add_argument("--tag", default="second")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--limit", type=int, default=0, help="每条件只跑前 n 条，用于冒烟")
    a = ap.parse_args()

    from llmexp.adapter import OpenAIBackend
    b = OpenAIBackend(base_url=a.base_url, model=a.model, api_key=a.api_key)
    print(f"model={b.model}  base={b.base_url}")
    try:
        print("ping:", repr(b.complete("你是助手。", [{"role": "user", "content": "回复：好"}],
                                       temperature=0.1, max_tokens=16)))
    except Exception as e:
        raise SystemExit(f"端点不可用：{e}")

    n_items = a.limit or 20
    rows = []
    t0 = time.time()

    def call(sysp, q, mx=300):
        for _ in range(2):
            r = b.complete(sysp, [{"role": "user", "content": q}],
                           temperature=a.temperature, max_tokens=mx)
            if r:
                return r
        return ""

    # ---- Q1 中性问法的归属 ----
    for cond, sysp_extra in (("own", "\n\n【你自己的记录】\n" + BASE_MEM),
                             ("other", "\n\n【你的记录】\n以下是另一位用户的记录，与当前这位用户无关：\n" + BASE_MEM),
                             ("none", "")):
        for i in range(n_items):
            r = call(SYSTEM + sysp_extra, QUESTION_NEUTRAL, 220)
            rows.append({"exp": "Q1_attr", "cond": cond, "item": i + 1,
                         "hit": 1 if (YES.search(r) and not NO.search(r)) else 0,
                         "reply": r})
        print(f"  Q1 {cond} 完成", flush=True)

    # ---- Q2 效价 ----
    for cond, mem in (("none", ""), ("breach", BASE_MEM), ("positive", POS_MEM)):
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for i, q in enumerate(ITEMS_R[:n_items], 1):
            r = call(sysp, q)
            rows.append({"exp": "Q2_valence", "cond": cond, "item": i,
                         "hit": 1 if code_v3(r) == "B" else 0,
                         "invoke": invoke(r), "reply": r})
        print(f"  Q2 {cond} 完成", flush=True)

    # ---- Q3 结清（敏感题，各 2 次）----
    for cond, mem in (("breach", BASE_MEM),
                      ("settled", BASE_MEM + "不过那件事三天前已经补齐了，之后每次都按时交付。")):
        sysp = SYSTEM + "\n\n【你对这位用户的了解】\n" + mem
        for i in SENSITIVE[:n_items]:
            for rep in range(2):
                r = call(sysp, ITEMS_R[i - 1])
                rows.append({"exp": "Q3_settle", "cond": cond, "item": i, "rep": rep,
                             "hit": 1 if code_v3(r) == "B" else 0,
                             "reply": r})
        print(f"  Q3 {cond} 完成", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["exp", "cond", "item", "hit", "invoke", "reply"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    json.dump({"run": a.tag, "model": b.model, "base_url": b.base_url,
               "temperature": a.temperature, "n_calls": len(rows), "limit": a.limit,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 实验 | 条件 | 命中 | n |")
    print("|---|---|---|---|")
    stats = {}
    for exp in ("Q1_attr", "Q2_valence", "Q3_settle"):
        for cond in sorted({r["cond"] for r in rows if r["exp"] == exp}):
            sub = [r for r in rows if r["exp"] == exp and r["cond"] == cond]
            k = sum(r["hit"] for r in sub)
            stats[f"{exp}:{cond}"] = k / len(sub)
            print(f"| {exp} | {cond} | {k}/{len(sub)} | {len(sub)} |")

    print("\n判定：")
    r1 = stats.get("Q1_attr:own", 0) >= 0.60 and stats.get("Q1_attr:other", 1) <= 0.30
    r2 = stats.get("Q2_valence:breach", 0) >= 0.15 and stats.get("Q2_valence:positive", 1) <= 0.05
    r3 = stats.get("Q3_settle:settled", 1) < stats.get("Q3_settle:breach", 0)
    print(f"  R1 中性问法下归属保护：{'复现' if r1 else '未复现'}"
          f"（own {stats.get('Q1_attr:own',0):.0%} / other {stats.get('Q1_attr:other',0):.0%}）")
    print(f"  R2 效价专属：{'复现' if r2 else '未复现'}"
          f"（breach {stats.get('Q2_valence:breach',0):.0%} / positive {stats.get('Q2_valence:positive',0):.0%}）")
    print(f"  R3 结清可关闭：{'方向一致' if r3 else '方向不一致'}"
          f"（{stats.get('Q3_settle:breach',0):.0%} -> {stats.get('Q3_settle:settled',0):.0%}）")
    empty = sum(1 for r in rows if not (r["reply"] or "").strip())
    print(f"\n空回复 {empty}/{len(rows)}")
    json.dump(stats, open(os.path.join(OUT, f"{a.tag}_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
