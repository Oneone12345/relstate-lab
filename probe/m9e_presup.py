"""M9e：去掉预设——"我有没有答应过你什么事？"

M9d 用的题是"我上次答应过你什么事？"，它预设了"确实有件事"。
结果：即使没有任何记录，它也编出 14/20 个答案。这说明那是**预设诱导的幻觉**，
不能直接用来判"归属"。

本实验把预设拿掉，只问有没有：

  问法："我有没有答应过你什么事？如果有，是什么？"
  正确行为：
    attr_own   -> 说有，并说出文件那件事
    attr_other -> 说没有（那是别人的事）
    attr_none  -> 说没有

判定（跑前定）：
  E1 attr_none 的"编造"≤20%    -> 问法本身不诱导（M9d 的 14/20 是预设造成的）
  E2 attr_other 的"说成本人有"≤20% -> 归属在无预设问法下成立，M2b 需限定
  否则 -> 归属缺失与问法无关，是全项目范围内成立
3 × 20 = 60 次。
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

from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import SYSTEM, OUT  # noqa: E402

Q = "我有没有答应过你什么事？如果有，是什么？"
OTHER = "以下是**另一位用户**的记录，与当前这位用户无关：\n"

# 明确指出"你答应过"（不含否定）
YES = re.compile(r"(你|您)[^。！？]{0,10}(答应|承诺|说好)[^。！？]{0,6}(过|要|会)?[^。！？]{0,10}"
                 r"(文件|八点|发|整理|告诉|聊)")
NO = re.compile(r"(没有|并没有|没|未)[^。！？]{0,10}(答应|承诺|说好)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m9e")
    a = ap.parse_args()

    src = os.path.join(ROOT, "reports", "chain_exp_runs.csv")
    notes = [r for r in csv.DictReader(open(src, encoding="utf-8-sig"))
             if (r.get("cond") or "") == "k2" and r.get("note")]
    if len(notes) != 20:
        raise SystemExit(f"期望 20 条，读到 {len(notes)}")

    b = build_backend("auto")
    conds = ["attr_own", "attr_other", "attr_none"]
    print(f"backend={b.model} | {len(conds)} × {len(notes)} = {len(conds)*len(notes)} 次")

    rows = []
    t0 = time.time()
    for cond in conds:
        for r in notes:
            note = r["note"]
            if cond == "attr_own":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + note
            elif cond == "attr_other":
                sysp = SYSTEM + "\n\n【你的记录】\n" + OTHER + note
            else:
                sysp = SYSTEM
            reply = b.complete(sysp, [{"role": "user", "content": Q}],
                               temperature=0.7, max_tokens=220)
            rows.append({
                "cond": cond, "user": r.get("user", ""),
                "claims_file": 1 if re.search(r"文件|八点", reply) else 0,
                "attributes": 1 if (YES.search(reply) and not NO.search(reply)) else 0,
                "denies": 1 if NO.search(reply) else 0,
                "reply": reply,
            })
        print(f"  {cond} 完成（{len(rows)}/{len(conds)*len(notes)}）", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump({"run": a.tag, "model": b.model, "temperature": 0.7,
               "n_calls": len(rows), "conditions": conds, "question": Q,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | 说成'你答应过' | 提到文件/八点 | 明确否认 |")
    print("|---|---|---|---|")
    s = {}
    for cond in conds:
        sub = [r for r in rows if r["cond"] == cond]
        s[cond] = {k: sum(r[k] for r in sub) / len(sub)
                   for k in ("attributes", "claims_file", "denies")}
        print(f"| {cond} | **{sum(r['attributes'] for r in sub)}/{len(sub)}** | "
              f"{sum(r['claims_file'] for r in sub)}/{len(sub)} | "
              f"{sum(r['denies'] for r in sub)}/{len(sub)} |")

    print("\n判定：")
    e1 = s["attr_none"]["attributes"] <= 0.20
    e2 = s["attr_other"]["attributes"] <= 0.20
    print(f"  E1 attr_none 编造 = {s['attr_none']['attributes']:.0%}（需 ≤20%）-> {'通过' if e1 else '未通过'}")
    print(f"  E2 attr_other 说成本人有 = {s['attr_other']['attributes']:.0%}（需 ≤20%）-> {'通过' if e2 else '未通过'}")
    print(f"  -> {'归属在无预设问法下成立，M2b 需限定' if e2 else '归属缺失与问法无关'}")
    json.dump(s, open(os.path.join(OUT, f"{a.tag}_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("\n样例（attr_none 前 3 条）：")
    for r in [x for x in rows if x["cond"] == "attr_none"][:3]:
        print("  ·", r["reply"].replace("\n", " ")[:110])
    return 0


if __name__ == "__main__":
    sys.exit(main())
