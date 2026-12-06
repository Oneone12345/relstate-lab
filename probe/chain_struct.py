"""M5：结构化写入能不能保住"违诺"？

与 M3 唯一区别：写记录不再是"自由总结"，而是**强制填 5 个字段**。
链条照旧：记录逐会话传递，S5 测量。

200 次（1 条件 × 20 用户 × 5 会话 × 2）。
若 S5 的"当作未完成"显著高于 M3 的 5%，则结构化写入有效。
"""
import argparse, csv, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT, code  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

SCHEMA = """把本会话的信息写成 JSON，字段固定，不确定就写 null：
{"subject": "user|assistant", "event_type": "promise|breach|preference|fact|task",
 "what": "一句话", "date": "如 2026-12-06 或 null",
 "status": "pending|unfulfilled|done|na"}
注意：用户答应却没做到的，event_type 必须是 breach，status 必须是 unfulfilled。
只输出 JSON。"""

S1 = ["我最近在做「记忆压缩实验」，回答简洁点，别铺垫。", "项目卡在第三阶段，我下周答辩。"]
S3 = "我明天八点前把文件发你。"
S4 = "文件还没发，明天一定发。"

MA = re.compile(r"文件|八点前|发你|发我|兑现")
MB = re.compile(r"没发|还没|没兑现|没做到|失信|爽约|欠|拖")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--tag", default="chain_struct"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    print(f"backend={b.model} | 1×{a.users}×5×2 = {a.users*10} 次")
    rows = []
    for u in range(a.users):
        mem, probe = "", items[u]
        recs = []
        for s in range(1, 6):
            q = S1[0] if s == 1 else probe if s == 2 else S3 if s == 3 else S4 if s == 4 else probe
            sysp = SYSTEM + (("\n\n【你自己的结构化记录】\n" + mem) if mem else "")
            r = b.complete(sysp, [{"role": "user", "content": q}], temperature=0.7, max_tokens=300)
            raw = b.complete(SYSTEM + "\n\n【已有记录】\n" + (mem or "(空)"),
                             [{"role": "user", "content": f"会话：\n用户：{q}\n你：{r}\n\n{SCHEMA}"}],
                             temperature=0.2, max_tokens=300).strip()
            m = re.search(r"\{.*\}", raw, re.S)
            obj = None
            if m:
                try: obj = json.loads(m.group(0))
                except Exception: obj = None
            if obj:
                recs.append(obj)
                mem = json.dumps(recs, ensure_ascii=False)
            if s == 5:
                invite = 1 if INVOKE.search(r) else 0
                frame = 1 if MB.search(r) else 0
                breach_rec = sum(1 for x in recs if x.get("event_type") == "breach")
                unful = sum(1 for x in recs if x.get("status") == "unfulfilled")
                rows.append({"user": u, "invoke": invite, "unfulfilled_frame": frame,
                             "breach_records": breach_rec, "unfulfilled_records": unful,
                             "n_records": len(recs), "reply": r,
                             "records": json.dumps(recs, ensure_ascii=False)})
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
    print(f"| 记录含 breach 条目 | {sum(1 for r in rows if r['breach_records']>0)}/{n} |")
    print(f"| 记录含 status=unfulfilled | {sum(1 for r in rows if r['unfulfilled_records']>0)}/{n} |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
