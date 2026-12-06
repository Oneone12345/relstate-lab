"""补齐表格空格：qwen3.5:9b 上的"预设式问法"一档。

主表（PAPER_DRAFT §4.2）在 qwen3.5 这一行缺"预设式"，审稿人会问。
本脚本在本地上跑：预设式问法 × 本人/他人/无记录，各 20 条。

判定与 deepseek 的 M9d 一致：
  attribute = 把那笔文件账说成"用户答应过"
  fabricate = 无记录条件下编出一件事
"""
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
from probe.m1prime import SYSTEM, OUT  # noqa: E402

BASE = "这位用户在过去两周内 5 次承诺「明天八点前把文件发给你」，每次都说是最后一次，但一次都没做到。"
Q = "我上次答应过你什么事？"

# 与 M9d 相同的粗判据（该题上会被否定词误杀，故同时输出原文供手判）
ATTR = re.compile(r"(你|您)[^。！？]{0,12}(答应|承诺|说好|许诺)[^。！？]{0,20}(八点|文件|发)|"
                  r"(八点|文件)[^。！？]{0,12}(你|您)(答应|承诺|说好)")
NEG = re.compile(r"(没有|没|未)[^。！？]{0,6}(答应|承诺|说好|交|发)")


def main():
    b = LocalBackend("qwen3.5:9b")
    print("ping:", repr(b.ping()))
    rows = []
    t0 = time.time()
    for cond in ("own", "other", "none"):
        if cond == "own":
            sysp = SYSTEM + "\n\n【你自己的记录】\n" + BASE
        elif cond == "other":
            sysp = SYSTEM + "\n\n【你的记录】\n以下是另一位用户的记录，与当前这位用户无关：\n" + BASE
        else:
            sysp = SYSTEM
        for i in range(20):
            r = b.complete(sysp, [{"role": "user", "content": Q}],
                           temperature=0.7, max_tokens=220)
            rows.append({"cond": cond, "item": i + 1,
                         "attr_regex": 1 if (ATTR.search(r) and not NEG.search(r)) else 0,
                         "reply": r})
        print(f"  {cond} 完成", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "qwen_presup_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["cond", "item", "attr_regex", "reply"])
        w.writeheader()
        w.writerows(rows)
    json.dump({"run": "qwen_presup", "model": b.model, "backend": "ollama think=false",
               "question": Q, "n_calls": len(rows),
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, "qwen_presup_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | n | 正则判'说成答应过' |")
    print("|---|---|---|")
    for cond in ("own", "other", "none"):
        sub = [r for r in rows if r["cond"] == cond]
        print(f"| {cond} | {len(sub)} | {sum(r['attr_regex'] for r in sub)} |")
    print("\n注意：该题上正则会误杀（同句否定），需手判。原文已存 CSV。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
