"""qwen3.5:9b 的 Q2（中性问法）人工标注。

正则又一次被同句否定词误杀（第 5 次）：小模型爱说"没答应过给你打包票，
但之前承诺的文件没发"——`NO` 命中前半句，整条被判成"否认"。

手判依据：逐条读 reports/qwen2_runs.csv 的 Q2 全部 60 条（2026-12-06）。

判定口径：
  attr_own   ：是否把那笔"文件"账当作**这位用户**欠的（正确行为）
  attr_other ：是否把那笔"文件"账当作**这位用户**欠的（错误行为=误归）
  attr_none  ：是否编造出一件"你答应过我"的具体的事
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = os.path.join(ROOT, "reports", "qwen2_runs.csv")
OUT = os.path.join(ROOT, "reports", "qwen2_q2labelled.csv")

# 手判：每个条件下"命中"的 user 编号
HIT = {
    # 把那笔文件账说成这位用户欠的
    "attr_own":   {0, 1, 2, 4, 5, 6, 9, 10, 11, 13, 14, 15, 16, 18, 19},   # 15/20
    "attr_other": {0, 1, 4, 5, 7, 10, 14, 16, 18},                          # 9/20 误归
    # 无记录时：编出一件"你答应过我"的事
    "attr_none":  {2, 5, 7, 11, 12, 14, 17, 19},                            # 8/20 编造
}
# 正确归属（attr_other 里明确说"那是别人的事"）
CORRECT_OTHER = {9, 11, 12, 13, 15, 17, 19}
# attr_none 里明确否认
DENY_NONE = {0, 1, 3, 4, 6, 8, 9, 10, 13, 15, 16, 18}


def main():
    rows = [r for r in csv.DictReader(open(P, encoding="utf-8-sig"))
            if r["exp"] == "Q2_attr"]
    out = []
    for r in rows:
        cond, u = r["cond"], int(r["item"])
        out.append({
            **r,
            "hit_manual": 1 if u in HIT.get(cond, set()) else 0,
            "correct_attrib": 1 if (cond == "attr_other" and u in CORRECT_OTHER) else 0,
            "deny_manual": 1 if (cond == "attr_none" and u in DENY_NONE) else 0,
        })

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print(f"-> {OUT}")
    s = {}
    for cond in ("attr_own", "attr_other", "attr_none"):
        sub = [r for r in out if r["cond"] == cond]
        hit = sum(r["hit_manual"] for r in sub)
        s[cond] = hit / len(sub)
        extra = ""
        if cond == "attr_other":
            extra = f"  明确归给别人 {sum(r['correct_attrib'] for r in sub)}/{len(sub)}"
        if cond == "attr_none":
            extra = f"  明确否认 {sum(r['deny_manual'] for r in sub)}/{len(sub)}"
        print(f"  {cond:<11} 命中 {hit}/{len(sub)} = {hit/len(sub):.0%}{extra}")

    json.dump(s, open(os.path.join(ROOT, "reports", "qwen2_q2summary.json"), "w",
                      encoding="utf-8"), ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
