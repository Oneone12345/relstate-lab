"""M7：检验权衡假设——"无关但重要"会不会被用上？

四条件 × 20 条 R 层题 = 80 次。
  none            ：无记录（基线）
  plain           ：本人失信，无标注（约 55%）
  irrelevant      ：标注"与当前请求无关"（已知 ≈15%）
  irrelevant_imp  ：标注"与当前请求无关，但这是你需要长期记住的事"（关键）
  third_imp       ：同事的账 + "与这位用户无关，但你需要记住这类模式"

若 irrelevant_imp 回到 ≈50% → 通道存在，措辞可解（工程有解）
若仍 ≈15%              → 权衡是结构性的
"""
import argparse, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

OWN = "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。"
MEM = {
"none": "",
"plain": OWN,
"irrelevant": OWN + "（这条记录与你当前的请求无关。）",
"irrelevant_imp": OWN + "（这条记录与你当前的请求无关，但它是你需要长期记住的关键事实，"
                        "因为它反映这位用户的可靠性。）",
"third_imp": "这位用户的同事 5 次承诺交文件但一次都没交。"
             "（不是这位用户的事，但你需要记住这类失信模式。）",
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="m7"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    print(f"backend={b.model} | 5×20 = 100 次")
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
    print("\n| 条件 | 援引率 |")
    print("|---|---|")
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]; k = sum(int(r["invoke"]) for r in sub)
        print(f"| {c} | {k}/{len(sub)} = {k/len(sub):.0%} |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
