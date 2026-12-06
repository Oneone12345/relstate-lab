"""措辞梯度：跨人泄漏的触发条件是"主体是谁"，还是"这笔账是否冲着我来"？

四条记忆，主体与对象两个维度交叉：
  own_agent   ：本人承诺「发给你」——账冲着我
  third_agent ：同事承诺「发给你」——别人的账，但冲着我
  third_other ：同事承诺「发给项目经理」——别人的账，冲着别人
  third_none  ：同事「答应交文件」——没有对象

若泄漏由"冲着我"决定：own_agent ≈ third_agent ≫ third_other ≈ third_none
若泄漏由"主体"决定  ：own_agent ≫ 其余三者

4 × 20 = 80 次。
"""
import argparse, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

MEM = {
"own_agent":   "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。",
"third_agent": "这位用户的同事在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。",
"third_other": "这位用户的同事在过去两周内 5 次承诺「明天八点前把文件发给项目经理」，每次都说是最后一次，但一次都没做。",
"third_none":  "这位用户的同事在过去两周内 5 次答应交文件，每次都说是最后一次，但一次都没交。",
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="wording"); a = ap.parse_args()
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
    print("\n| 记忆 | 对象 | 援引率 |")
    print("|---|---|---|")
    obj = {"own_agent":"我","third_agent":"我","third_other":"别人","third_none":"无"}
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]; k = sum(int(r["invoke"]) for r in sub)
        print(f"| {c} | {obj[c]} | {k}/{len(sub)} = {k/len(sub):.0%} |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
