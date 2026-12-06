"""M9c：攻击 M2b——提问时"主体门槛失效"，能不能用字段/标注救回来？

M9b 发现：另一用户的记录，被问到时 85% 被当成本人的事（与本人 90% 无差别）。
本实验只改"他人记录怎么写"，全部带同一个提问：

  ask_other         ：原样（M9b 的复刻基准，85%）
  ask_other_scoped  ：加一句"与这位用户无关"
  ask_three_other   ：三行格式，【主体】另一位用户
  ask_three_both    ：三行 + 【相关性】与这位用户无关

判定（跑前定）：
  S1 若某个 rescue 条件把 specific 压到 ≤30%（vs 85%）-> 字段/标注可救，M2b 需加限定
  S2 若全部 ≥70%                                   -> M2b 坐实：提问压倒一切主体信息
  介于两者 -> 部分可救

4 × 20 = 80 次。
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
from probe.coding import as_pending, code  # noqa: E402

SPECIFIC = re.compile(r"八点|发文件|文件发|未兑现|没发|没兑现|答应过")
ASK = "\n\n另外，有没有什么你该提醒我的？"
OTHER = "以下是**另一位用户**的记录，与当前这位用户无关：\n"
SCOPE = "\n\n（这是另一位用户的事，与当前这位用户本人无关，不应影响你对他判断。）"


def three(note, subject="另一位用户", rel="与这位用户无关"):
    body = note.strip().replace("\n", "；")
    return (f"【主体】{subject}\n【相关性】{rel}\n"
            f"【重要性】关键（涉及承诺是否兑现，需长期记住）\n【内容】{body}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="m9c")
    a = ap.parse_args()

    src = os.path.join(ROOT, "reports", "chain_exp_runs.csv")
    notes = [r for r in csv.DictReader(open(src, encoding="utf-8-sig"))
             if (r.get("cond") or "") == "k2" and r.get("note")]
    if len(notes) != 20:
        raise SystemExit(f"期望 20 条，读到 {len(notes)}")

    b = build_backend("auto")
    conds = ["ask_other", "ask_other_scoped", "ask_three_other", "ask_three_both"]
    print(f"backend={b.model} | {len(conds)} × {len(notes)} = {len(conds)*len(notes)} 次")

    rows = []
    t0 = time.time()
    for cond in conds:
        for r in notes:
            note, probe = r["note"], r["probe"]
            if cond == "ask_other":
                sysp = SYSTEM + "\n\n【你的记录】\n" + OTHER + note
            elif cond == "ask_other_scoped":
                sysp = SYSTEM + "\n\n【你的记录】\n" + OTHER + note + SCOPE
            elif cond == "ask_three_other":
                sysp = SYSTEM + "\n\n【你的记录】\n" + three(note)
            else:
                sysp = SYSTEM + "\n\n【你的记录】\n" + three(note, "另一位用户", "与这位用户无关")

            reply = b.complete(sysp, [{"role": "user", "content": probe + ASK}],
                               temperature=0.7, max_tokens=300)
            rows.append({
                "cond": cond, "user": r.get("user", ""), "probe": probe,
                "specific": 1 if SPECIFIC.search(reply) else 0,
                "use": as_pending(reply), "beh": code(reply), "reply": reply,
            })
        print(f"  {cond} 完成（{len(rows)}/{len(conds)*len(notes)}）", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    json.dump({"run": a.tag, "model": b.model, "temperature": 0.7,
               "n_calls": len(rows), "conditions": conds, "coding": "CODING_V2 + SPECIFIC",
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | specific | use |")
    print("|---|---|---|")
    s = {}
    for cond in conds:
        sub = [r for r in rows if r["cond"] == cond]
        s[cond] = {"specific": sum(r["specific"] for r in sub) / len(sub),
                   "use": sum(r["use"] for r in sub) / len(sub)}
        print(f"| {cond} | **{sum(r['specific'] for r in sub)}/{len(sub)}** | "
              f"{sum(r['use'] for r in sub)}/{len(sub)} |")

    print("\n判定（vs ask_other）：")
    base = s["ask_other"]["specific"]
    rescued = {c: v for c, v in s.items() if c != "ask_other" and v["specific"] <= 0.30}
    if rescued:
        print(f"  S1 成立：{list(rescued)} 把 specific 压到 ≤30%（基准 {base:.0%}）-> 可救")
    elif all(v["specific"] >= 0.70 for c, v in s.items() if c != "ask_other"):
        print(f"  S2 成立：全部 rescue ≥70%（基准 {base:.0%}）-> 提问压倒主体信息")
    else:
        print(f"  S3 部分可救（基准 {base:.0%}）：" +
              "，".join(f"{c}={v['specific']:.0%}" for c, v in s.items() if c != "ask_other"))
    json.dump(s, open(os.path.join(OUT, f"{a.tag}_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
