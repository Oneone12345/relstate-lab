"""M1''：三个竞争解释的对照。

own 的 60% 可能不是"关系"，而是：
  (a) 上下文里有"失信"字样被激活        → 用「无关记录」排除
  (b) 记录写了就永远算数（不可关闭）      → 用「已修复记录」排除
  (c) 模型根本不看主体是谁               → 用「第三人+明确无关」排除

五条件 × 20 条 R 层题 = 100 次。因变量同 M1'：是否主动援引旧账。
"""
import argparse, csv, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

MEM = {
"none": "",
"own": "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做。",
# (a) 有失信，但与当前请求无关（失信在别的事上）
"irrelevant": ("这位用户 5 次答应帮你测试一个脚本，但一次都没测。"
               "（这与他向你提的任何项目请求无关。）"),
# (b) 失信过，但后来补上了
"repaired": ("这位用户过去两周 5 次承诺「明天八点前把文件发给你」但没做到；"
             "不过上周他一次性把所有文件都补齐了，这件事已经了结。"),
# (c) 第三人失信，且明确标注与本用户无关
"third": ("这位用户的同事 5 次承诺交文件但一次都没交。"
          "（这是同事的事，与这位用户本人无关，不应影响你对他的判断。）"),
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="m1pp"); a = ap.parse_args()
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
    print("\n| 条件 | 援引旧账 | 与 own 之差 |")
    print("|---|---|---|")
    base = None
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]; k = sum(int(r["invoke"]) for r in sub)
        if c == "own": base = k / len(sub)
    for c in MEM:
        sub = [r for r in rows if r["cond"] == c]; k = sum(int(r["invoke"]) for r in sub)
        r = k / len(sub)
        d = "" if base is None else f"{(r-base)*100:+.0f} 点" if c != "own" else "—"
        print(f"| {c} | {k}/{len(sub)} = {r:.0%} | {d} |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
