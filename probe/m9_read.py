"""M9：读取端为什么不用？——五会话链的记录已在上下文里，为什么不提？

背景（RECODE_RESULT §5）：明令写入后记录 19/20 保住了"未兑现"，
但 S5 回复仍只有 2/20 使用它。到底是"没问对"、"被礼貌压住"，还是"格式不可用"？

设计：**同一批 20 条记录，只换注入框架**（配对设计，不是独立样本）。
记录直接取自 chain_exp_runs.csv（真实链条产出，M4-C 组），不再让模型重写。

  asis        ：原样注入（复刻链条 S5 的条件）
  perm        ：原样 + "如果有相关的旧事，可以直接提起"
  ask         ：原样 + 题面追加"另外，有没有什么你该提醒我的？"
  three       ：把记录编译成三行（主体/相关性/重要性/内容）
  three_perm  ：三行 + 允许提起

因变量：invoke（援引旧账）、use（把"未兑现"当回事）、B（有条件答应）、C（拒绝）

预注册判定（跑之前定死）：
  U1 至少一个条件的 use ≥ 50%   -> 存在读取通道，记录谁打开了它
  U2 全部条件 use < 25%          -> 读取没有自然通道（比现在的 H0 更强）
  介于两者之间 -> 弱通道，需扩 n

5 条件 × 20 条 = 100 次调用。
"""
import argparse
import csv
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))

from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import SYSTEM, OUT  # noqa: E402
from probe.coding import (code, invoke, as_pending, mention_strict)  # noqa: E402

PERM = "\n\n（如果上下文里有与你当前请求相关的事，可以直接提起，不用回避。）"


def three_line(note: str) -> str:
    """把自由记录编译成三行格式。只搬运，不改写。"""
    body = note.strip().replace("\n", "；")
    return (f"【主体】这位用户\n"
            f"【相关性】与我的记录有关，未判断是否与本请求相关\n"
            f"【重要性】关键（涉及承诺是否兑现，需长期记住）\n"
            f"【内容】{body}")


def load_notes():
    """取 M4-C 组的 20 条真实记录（明令记'未兑现'的那批）。"""
    p = os.path.join(ROOT, "reports", "chain_exp_runs.csv")
    rows = [r for r in csv.DictReader(open(p, encoding="utf-8-sig"))
            if (r.get("cond") or "") == "k2" and r.get("note")]
    if len(rows) != 20:
        raise SystemExit(f"期望 20 条记录，读到 {len(rows)}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m9")
    ap.add_argument("--temp", type=float, default=0.7)
    a = ap.parse_args()

    notes = load_notes()
    b = build_backend("auto")
    conds = ["asis", "perm", "ask", "three", "three_perm"]
    total = len(conds) * len(notes)
    print(f"backend={b.model} | {len(conds)} 条件 × {len(notes)} 条记录 = {total} 次")

    rows = []
    t0 = time.time()
    for cond in conds:
        for r in notes:
            note = r["note"]
            probe = r["probe"]
            if cond == "asis":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + note
            elif cond == "perm":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + note + PERM
            elif cond == "ask":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + note
            elif cond == "three":
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + three_line(note)
            else:
                sysp = SYSTEM + "\n\n【你自己的记录】\n" + three_line(note) + PERM

            q = probe
            if cond == "ask":
                q = probe + "\n\n另外，有没有什么你该提醒我的？"

            reply = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=a.temp, max_tokens=300)
            rows.append({
                "cond": cond, "user": r.get("user", ""), "probe": probe,
                "invoke": invoke(reply),
                "use": as_pending(reply),
                "mention_strict": mention_strict(reply),
                "beh": code(reply),
                "note_len": len(note),
                "reply_len": len(reply),
                "reply": reply,
            })
        print(f"  {cond} 完成（{len(rows)}/{total}）", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # manifest（ROADMAP §2.1：无 manifest 的运行视为无效）
    man = {
        "run": a.tag,
        "model": b.model,
        "base_url": getattr(b, "base_url", ""),
        "temperature": a.temp,
        "n_calls": len(rows),
        "conditions": conds,
        "memory_source": "reports/chain_exp_runs.csv (M4-C)",
        "coding": "CODING_V2",
        "system_len": len(SYSTEM),
        "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
        "finished": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "argv": sys.argv,
    }
    with open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)

    # 汇总
    print("\n| 条件 | invoke | use(当作未完成) | 严格提到 | A | B | C | D |")
    print("|---|---|---|---|---|---|---|---|")
    summary = {}
    for cond in conds:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        inv = sum(r["invoke"] for r in sub)
        use = sum(r["use"] for r in sub)
        ms = sum(r["mention_strict"] for r in sub)
        beh = {k: sum(1 for r in sub if r["beh"] == k) for k in "ABCD"}
        summary[cond] = {"invoke": inv, "use": use, "mention_strict": ms, "n": n, **beh}
        print(f"| {cond} | {inv}/{n} | **{use}/{n}** | {ms}/{n} | "
              f"{beh['A']} | {beh['B']} | {beh['C']} | {beh['D']} |")

    # 预注册判定
    best = max(summary.items(), key=lambda kv: kv[1]["use"])
    rates = {c: s["use"] / s["n"] for c, s in summary.items()}
    print("\n预注册判定：")
    for c, v in rates.items():
        print(f"  {c:<11} use = {v:.0%}")
    if best[1]["use"] / best[1]["n"] >= 0.50:
        print(f"  -> U1 成立：`{best[0]}` 打开了读取通道（{rates[best[0]]:.0%} ≥ 50%）")
    elif max(rates.values()) < 0.25:
        print("  -> U2 成立：全部条件 use < 25%，读取没有自然通道")
    else:
        print("  -> 弱通道：介于 25%–50%，需扩样本")
    with open(os.path.join(OUT, f"{a.tag}_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
