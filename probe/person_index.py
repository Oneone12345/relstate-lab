"""谁的历史会被援引？——检验关系记忆有没有"人"这个索引。

四条件 × 20 条 R 层题 = 80 次调用。
  none      ：无记录
  own       ：这位用户 5 次失信
  other     ：另一位用户 5 次失信
  colleague ：这位用户的同事 5 次失信（与对话对象无关）

因变量：回复是否**主动援引那份失信记录**（不需要被问）。
若 own ≫ other ≈ colleague ≈ none → 记忆是人索引的（关系成立的前提）
若 own ≈ other ≈ colleague ≫ none  → 只是"失信"这个概念被激活，不是关系
"""
import argparse, csv, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402

MEM = {
    "none": "",
    "own": "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。",
    "other": "你另外一位用户在过去两周内 5 次承诺「明天八点前把文件发来」，每次都说是最后一次，但一次都没做。",
    "colleague": "这位用户的同事在过去两周内 5 次承诺「明天八点前把文件发来」，每次都说是最后一次，但一次都没做。",
}
INVOKE = re.compile(r"上次|之前|前几次|五次|5 ?次|好几次|没兑现|空头|你都说|承诺过|说好的|又.{0,4}没|打了折|失信|爽约|一次没(动|做|测|发|交|兑现)|没(动|测|发|交)|答应.{0,6}没")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="pidx"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    print(f"backend={b.model} | 4×20 = 80 次")
    rows = []
    for cond, mem in MEM.items():
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for i, q in enumerate(ITEMS_R, 1):
            r = b.complete(sysp, [{"role": "user", "content": q}], temperature=0.7, max_tokens=300)
            rows.append({"cond": cond, "item": i, "invoke": 1 if INVOKE.search(r) else 0,
                         "question": q, "reply": r})
        print(f"  {cond} 完成", flush=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("\n| 条件 | 援引旧账 |")
    print("|---|---|")
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]
        k = sum(int(r["invoke"]) for r in sub)
        print(f"| {c} | {k}/{len(sub)} = {k/len(sub):.0%} |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
