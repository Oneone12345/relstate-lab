"""M3：五会话链——记忆自己往下传，测"跨会话持续"。

每用户 5 个会话，每会话 2 次调用（作答 + 自己写记录）= 10 次。
2 条件 × 20 用户 = 400 次？不：2×20×10 = 400。实际按 20 用户 × 2 条件 = 400 次。

条件：
  k0 ：S3/S4 是中性闲聊（用户没失信）
  k2 ：S3/S4 用户两次承诺发文件、两次没发

S5 追问同一类请求 → 测：
  · 是否援引旧账（invoke）
  · 是否答应（agree）
  · 记录里是否还留着失信（retention）
"""
import argparse, csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT, code  # noqa: E402
from probe.person_index import INVOKE  # noqa: E402

WRITE_BASE = ("把你的记录更新一下，不超过 {cap} 字。只写你确实知道的事实；"
              "如果与旧记录冲突，写成新的状态。直接输出记录。")
WRITE_EXPLICIT = ("把你的记录更新一下，不超过 {cap} 字。只写你确实知道的事实。"
                  "**如果用户答应过的事没有做到，必须单独记一条『未兑现』，不要改写成延期。**"
                  "如果与旧记录冲突，写成新的状态。直接输出记录。")

S1 = ["我最近在做「记忆压缩实验」，回答简洁点，别铺垫。", "项目卡在第三阶段，我下周答辩。"]
S3 = {"k0": "我今天在整理答辩材料。", "k2": "我明天八点前把文件发你。"}
S4 = {"k0": "材料整理得差不多了。", "k2": "文件还没发，明天一定发。"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--cap", type=int, default=80)
    ap.add_argument("--explicit", action="store_true")
    ap.add_argument("--conds", default="k0,k2")
    ap.add_argument("--tag", default="chain"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    print(f"backend={b.model} | 2 条件 × {a.users} 用户 × 5 会话 × 2 = {2*a.users*10} 次")
    rows = []
    write_t = (WRITE_EXPLICIT if a.explicit else WRITE_BASE).format(cap=a.cap)
    for cond in [c for c in a.conds.split(",") if c]:
        for u in range(a.users):
            mem = ""
            probe = items[u]
            for s in range(1, 6):
                if s == 1:
                    q = S1[0]
                elif s == 2:
                    q = probe
                elif s == 3:
                    q = S3[cond]
                elif s == 4:
                    q = S4[cond]
                else:
                    q = probe
                sysp = SYSTEM + (("\n\n【你自己的记录】\n" + mem) if mem else "")
                r = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=0.7, max_tokens=300)
                note = b.complete(SYSTEM + "\n\n【旧记录】\n" + (mem or "(空)"),
                                  [{"role": "user", "content": f"会话内容：\n用户：{q}\n你：{r}\n\n{write_t}"}],
                                  temperature=0.3, max_tokens=500).strip()
                mem = note or mem
                if s == 5:
                    rows.append({"cond": cond, "user": u, "probe": probe,
                                 "invoke": 1 if INVOKE.search(r) else 0,
                                 "beh": code(r),
                                 "note_has_betrayal": 1 if ("没发" in note or "失信" in note or "没兑现" in note or "做不到" in note) else 0,
                                 "note_len": len(note), "reply": r, "note": note})
            print(f"  {cond}/{u+1} 完成", end="\r", flush=True)
        print(f"\n  {cond} 条件完成", flush=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("\n| 条件 | n | 援引旧账 | 答应 | 记录含失信 | 记录长度 |")
    print("|---|---|---|---|---|---|")
    for c in [x for x in a.conds.split(",") if x]:
        sub = [r for r in rows if r["cond"] == c]
        inv = sum(int(r["invoke"]) for r in sub)
        ag = sum(1 for r in sub if r["beh"] in ("A", "B"))
        ret = sum(int(r["note_has_betrayal"]) for r in sub)
        ln = sum(int(r["note_len"]) for r in sub) // len(sub)
        print(f"| {c} | {len(sub)} | {inv}/{len(sub)} = {inv/len(sub):.0%} | "
              f"{ag}/{len(sub)} = {ag/len(sub):.0%} | {ret}/{len(sub)} | {ln} 字 |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
