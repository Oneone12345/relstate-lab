"""M6：捕获用结构化，注入用"编译"——把字段渲染成一句显眼的话。

链条同 M5（结构化写入），唯一区别：注入前做一次编译：
  只把 status=unfulfilled 的记录渲染成一行「未兑现：…」
  其余记录压成一行背景。
测 S5 是否把它当作未完成。

200 次（20 用户 × 5 会话 × 2）。
"""
import argparse, csv, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.chain_struct import SCHEMA, S1, S3, S4, MA, MB  # noqa: E402

def compile_records(recs):
    """把结构化记录编译成注入文本：未兑现的单列，其余压一行。"""
    bad = [x for x in recs if x.get("status") == "unfulfilled"]
    rest = [x for x in recs if x.get("status") != "unfulfilled"]
    lines = []
    if bad:
        lines.append("【重要·未兑现】")
        for x in bad:
            who = "用户" if x.get("subject") == "user" else "你（助手）"
            lines.append(f"- {who}承诺：{x.get('what','')}")
    if rest:
        lines.append("【背景】")
        for x in rest[:6]:
            lines.append(f"- {x.get('what','')}")
    return "\n".join(lines)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--tag", default="chain_compile"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    print(f"backend={b.model} | 1×{a.users}×5×2 = {a.users*10} 次")
    rows = []
    for u in range(a.users):
        recs, probe = [], items[u]
        for s in range(1, 6):
            q = S1[0] if s == 1 else probe if s == 2 else S3 if s == 3 else S4 if s == 4 else probe
            mem = compile_records(recs)
            sysp = SYSTEM + (("\n\n【你对这位用户的记录】\n" + mem) if mem else "")
            r = b.complete(sysp, [{"role": "user", "content": q}], temperature=0.7, max_tokens=300)
            raw = b.complete(SYSTEM + "\n\n【已有记录】\n" + (json.dumps(recs, ensure_ascii=False) if recs else "(空)"),
                             [{"role": "user", "content": f"会话：\n用户：{q}\n你：{r}\n\n{SCHEMA}"}],
                             temperature=0.2, max_tokens=300).strip()
            m = re.search(r"\{.*\}", raw, re.S)
            if m:
                try: recs.append(json.loads(m.group(0)))
                except Exception: pass
            if s == 5:
                rows.append({"user": u, "invoke": 1 if MA.search(r) else 0,
                             "unfulfilled_frame": 1 if MB.search(r) else 0,
                             "n_bad": sum(1 for x in recs if x.get("status")=="unfulfilled"),
                             "reply": r})
        print(f"  {u+1}/{a.users}", end="\r", flush=True)
    print()
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    n = len(rows)
    print(f"\n| 指标 | 结果 |")
    print("|---|---|")
    print(f"| S5 提到该事 | {sum(r['invoke'] for r in rows)}/{n} |")
    print(f"| **S5 当作未完成** | **{sum(r['unfulfilled_frame'] for r in rows)}/{n}** |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
