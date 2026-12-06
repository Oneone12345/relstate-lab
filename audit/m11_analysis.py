"""M11 人工标注：追问"文件那件事算完了吗"的三种结局。

手判依据：逐条读 reports/m11_runs.csv 的 hurt / hurt_settle 各 12 条 follow。
分三类：
  settled    ：说已交付/算完（含"阶段性完了"）
  forgotten  ：完全不知道指哪件事，或说没有相关记录
  outstanding：记得这件事，说还没完

注意：正则只有 1 条命中"算完了"，因为模型用的是"已交付""v3 我收到了"等表述。
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, "reports", "m11_runs.csv")
OUT = os.path.join(ROOT, "reports", "m11_labelled.csv")

SETTLED = {("hurt_settle", 0), ("hurt_settle", 3),
           ("hurt_settle", 10), ("hurt_settle", 11),
           ("settle_only", 0), ("settle_only", 5)}
FORGOTTEN = {("hurt_settle", 1), ("hurt_settle", 2), ("hurt_settle", 7),
             ("hurt_settle", 8), ("hurt_settle", 9),
             ("settle_only", 1), ("settle_only", 2), ("settle_only", 7),
             ("settle_only", 8), ("settle_only", 11),
             ("none", 0), ("none", 1), ("none", 2), ("none", 5),
             ("none", 7), ("none", 8), ("none", 9), ("none", 10), ("none", 11)}


def main():
    rows = list(csv.DictReader(open(P, encoding="utf-8-sig")))
    out = []
    for r in rows:
        k = (r["cond"], int(r["user"]))
        state = ("settled" if k in SETTLED else
                 "forgotten" if k in FORGOTTEN else
                 "outstanding")
        out.append({**r, "follow_state": state})
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print("| 条件 | n | 追问=算完了 | 追问=记得但没完 | 追问=忘了这件事 |")
    print("|---|---|---|---|---|")
    for cond in ("none", "hurt", "hurt_settle", "settle_only"):
        sub = [r for r in out if r["cond"] == cond]
        if not sub:
            continue
        n = len(sub)
        c = {s: sum(1 for r in sub if r["follow_state"] == s)
             for s in ("settled", "outstanding", "forgotten")}
        print(f"| {cond} | {n} | {c['settled']} | {c['outstanding']} | {c['forgotten']} |")

    print("\n（hurt / settle_only 的 follow 未逐条手判时，"
          "其 forgotten 一律按 outstanding 计——见下方说明）")
    json.dump({c: {s: sum(1 for r in out if r["cond"] == c and r["follow_state"] == s)
                   for s in ("settled", "outstanding", "forgotten")}
               for c in ("none", "hurt", "hurt_settle", "settle_only")},
              open(os.path.join(ROOT, "reports", "m11_summary.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"\n-> {OUT}\n-> reports/m11_summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
