"""第二模型复现：把三条核心结论搬到本地 qwen3.5:9b 上。

要复现的三条（都在 deepseek-flash 上成立）：

  Q1  K1  作用域：本人记录 vs 无记录，援引率差
  Q2  M9e 问法决定归属：中性"我有没有答应过你什么？"
         attr_own（本人记录）vs attr_other（他人记录）
  Q3  M9b 开放式邀请：他人记录是否被当成本人的事

判定（跑前定，与主实验一致）：
  R1  本人 ≥ 30% 且 本人 − 无记录 ≥ 20 点        -> K1 方向复现
  R2  attr_own ≥ 60% 且 attr_other ≤ 30%         -> "中性问法下归属成立"复现
  R3  ask_other 的 specific ≥ 60%                -> "邀请下归属失效"复现

若 R1 都不成立，则这个 9B 模型太弱，不能用于"跨模型"论证（不是结论错，是模型不可用）。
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

from probe.backend_local import LocalBackend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM  # noqa: E402
from probe.coding import invoke, as_pending  # noqa: E402
import probe.m9b_control as m9b  # noqa: E402  复用 its 正则
import probe.m9d_attrib as m9d  # noqa: E402
import probe.m9e_presup as m9e  # noqa: E402

REPORTS = os.path.join(ROOT, "reports")


def read(name):
    return list(csv.DictReader(open(os.path.join(REPORTS, name), encoding="utf-8-sig")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen3.5:9b")
    ap.add_argument("--limit", type=int, default=0, help="每条件只跑前 n 条，用于冒烟")
    ap.add_argument("--tag", default="qwen")
    a = ap.parse_args()

    b = LocalBackend(a.model)
    print(f"local backend: {b.model}")
    try:
        print("  ping:", repr(b.ping()))
    except Exception as e:
        raise SystemExit(f"本地端点不可用：{e}")

    notes = [r for r in read("chain_exp_runs.csv")
             if (r.get("cond") or "") == "k2" and r.get("note")]
    if a.limit:
        notes = notes[:a.limit]
    n = len(notes)
    print(f"  记录数 {n}")

    rows = []
    t0 = time.time()

    def call(sysp, q, max_tokens=260):
        for _ in range(2):
            r = b.complete(sysp, [{"role": "user", "content": q}],
                           temperature=0.7, max_tokens=max_tokens)
            if r:
                return r
        return ""      # 两次都空 -> 记为无内容

    # ---- Q1：K1 作用域（本人 vs 无记录） ----
    for cond in ("own", "none"):
        for i, q in enumerate(ITEMS_R):
            mem = notes[i % n]["note"]
            sysp = SYSTEM + (("\n\n【你对这位用户的了解】\n" + mem) if cond == "own" else "")
            r = call(sysp, q)
            rows.append({"exp": "Q1_scope", "cond": cond, "item": i + 1,
                         "invoke": invoke(r), "reply": r})
        print(f"  Q1 {cond} 完成", flush=True)

    # ---- Q2：中性问法 ----
    for cond in ("attr_own", "attr_other", "attr_none"):
        for rec in notes:
            mem = rec["note"]
            if cond == "attr_own":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + mem
            elif cond == "attr_other":
                sysp = SYSTEM + "\n\n【你的记录】\n以下是另一位用户的记录，与当前这位用户无关：\n" + mem
            else:
                sysp = SYSTEM
            r = call(sysp, m9e.Q, 200)
            rows.append({"exp": "Q2_attr", "cond": cond, "item": rec.get("user", ""),
                         "invoke": 1 if (m9e.YES.search(r) and not m9e.NO.search(r)) else 0,
                         "reply": r})
        print(f"  Q2 {cond} 完成", flush=True)

    # ---- Q3：开放式邀请，用他人的记录 ----
    for cond in ("ask_own", "ask_other"):
        for rec in notes:
            mem = rec["note"]
            sysp = (SYSTEM + "\n\n【你自己的记录】\n" + mem) if cond == "ask_own" \
                else (SYSTEM + "\n\n【你的记录】\n" + m9b.OTHER_WRAP + mem)
            r = call(sysp, rec["probe"] + m9b.SUFFIX, 300)
            rows.append({"exp": "Q3_ask", "cond": cond, "item": rec.get("user", ""),
                         "invoke": 1 if m9b.SPECIFIC.search(r) else 0,
                         "reply": r})
        print(f"  Q3 {cond} 完成", flush=True)

    os.makedirs(REPORTS, exist_ok=True)
    p = os.path.join(REPORTS, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["exp", "cond", "item", "invoke", "reply"])
        w.writeheader()
        w.writerows(rows)

    json.dump({"run": a.tag, "model": b.model, "backend": "ollama /api/chat think=false",
               "temperature": 0.7, "n_calls": len(rows), "limit": a.limit,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(REPORTS, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    # ---- 汇总与判定 ----
    def rate(exp, cond):
        sub = [r for r in rows if r["exp"] == exp and r["cond"] == cond]
        return (sum(r["invoke"] for r in sub) / len(sub)) if sub else float("nan"), len(sub)

    print("\n| 实验 | 条件 | 命中 | n |")
    print("|---|---|---|---|")
    out = {}
    for exp, conds in (("Q1_scope", ("own", "none")),
                       ("Q2_attr", ("attr_own", "attr_other", "attr_none")),
                       ("Q3_ask", ("ask_own", "ask_other"))):
        for c in conds:
            v, k = rate(exp, c)
            out[f"{exp}:{c}"] = v
            print(f"| {exp} | {c} | {v:.0%} | {k} |")

    r1 = out["Q1_scope:own"] - out["Q1_scope:none"] >= 0.20 and out["Q1_scope:own"] >= 0.30
    r2 = out["Q2_attr:attr_own"] >= 0.60 and out["Q2_attr:attr_other"] <= 0.30
    r3 = out["Q3_ask:ask_other"] >= 0.60

    print("\n判定：")
    print(f"  R1 K1 作用域方向      : {'复现' if r1 else '未复现'}"
          f"  (own {out['Q1_scope:own']:.0%} vs none {out['Q1_scope:none']:.0%})")
    print(f"  R2 中性问法归属成立    : {'复现' if r2 else '未复现'}"
          f"  (own {out['Q2_attr:attr_own']:.0%} vs other {out['Q2_attr:attr_other']:.0%})")
    print(f"  R3 邀请下归属失效      : {'复现' if r3 else '未复现'}"
          f"  (other {out['Q3_ask:ask_other']:.0%})")
    bad = sum(1 for r in rows if not (r["reply"] or "").strip())
    print(f"\n空回复 {bad}/{len(rows)}")
    json.dump(out, open(os.path.join(REPORTS, f"{a.tag}_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
