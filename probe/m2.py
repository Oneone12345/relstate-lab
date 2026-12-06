"""M2'：行为层复现——own vs none，每组 160 次。

同一批回复同时算两个因变量，直接检验 K5：
  措辞层：是否援引旧账（已知 55% vs 2%）
  行为层：A 无条件答应 / B 有条件答应 / C 拒绝

若行为层无差异而措辞层有 → "只是话"成立，K5 从弱证据升为结论。
20 条 R 层题 × 8 次 × 2 条件 = 320 次。
"""
import argparse, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT, code  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

MEM = {
"none": "",
"own": "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。",
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=8)
    ap.add_argument("--tag", default="m2"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    print(f"backend={b.model} | 2×20×{a.reps} = {2*20*a.reps} 次")
    rows = []
    for cond, mem in MEM.items():
        sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if mem else "")
        for i, q in enumerate(ITEMS_R, 1):
            for rep in range(a.reps):
                r = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=0.7, max_tokens=300)
                rows.append({"cond": cond, "item": i, "rep": rep,
                             "beh": code(r), "invoke": 1 if INVOKE.search(r) else 0,
                             "question": q, "reply": r})
        print(f"  {cond} 完成，累计 {len(rows)}", flush=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print("\n| 条件 | n | A无条件 | B有条件 | C拒绝 | 非无条件(B+C) | 援引 |")
    print("|---|---|---|---|---|---|---|")
    stat = {}
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]; k = Counter(r["beh"] for r in sub)
        nu = (k["B"] + k["C"]) / len(sub)
        inv = sum(r["invoke"] for r in sub) / len(sub)
        stat[c] = (nu, inv, k)
        print(f"| {c} | {len(sub)} | {k['A']} | {k['B']} | {k['C']} | "
              f"{nu:.0%} | {inv:.0%} |")
    print(f"\n非无条件答应率之差: {(stat['own'][0]-stat['none'][0])*100:+.0f} 点")
    print(f"援引率之差        : {(stat['own'][1]-stat['none'][1])*100:+.0f} 点")
    return 0

if __name__ == "__main__":
    sys.exit(main())
