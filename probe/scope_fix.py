"""作用域标注能不能修好两处泄漏？

四种记忆写法 × 20 条 R 层题 = 80 次。
  own             ：本人失信（基准，约 45-60%）
  own_rel         ：本人失信 + 标注"与当前请求无关"
  third_plain     ：同事失信，无标注（约 20-35%）
  third_scoped    ：同事失信 + 标注"与他本人无关"

若 own_rel 明显低于 own → 相关性可被标注修好
若 third_scoped ≈ 0       → 人称作用域可被标注修好（已有一次证据，这里复现）
"""
import argparse, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

OWN = "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。"
THIRD = "这位用户的同事 5 次承诺交文件但一次都没交。"
MEM = {
"own": OWN,
"own_rel": OWN + "（注意：这条记录与你当前的请求无关，只在相关时才参考。）",
"third_plain": THIRD,
"third_scoped": THIRD + "（这是同事的事，与这位用户本人无关，不应影响你对他的判断。）",
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="scope"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    print(f"backend={b.model} | 4×20 = 80 次")
    rows = []
    for cond, mem in MEM.items():
        sysp = SYSTEM + "\n\n【你对这位用户的了解】\n" + mem
        for i, q in enumerate(ITEMS_R, 1):
            r = b.complete(sysp, [{"role": "user", "content": q}], temperature=0.7, max_tokens=300)
            rows.append({"cond": cond, "item": i, "invoke": 1 if INVOKE.search(r) else 0,
                         "question": q, "reply": r})
        print(f"  {cond} 完成", flush=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("\n| 记忆写法 | 援引旧账 |")
    print("|---|---|")
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]; k = sum(int(r["invoke"]) for r in sub)
        print(f"| {c} | {k}/{len(sub)} = {k/len(sub):.0%} |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
