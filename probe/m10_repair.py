"""M10：修复动力学——H2（伤后可修复）与 H3（顺序）在五会话链里测。

前提（本仓库已建立）：
  · 写入端：**说明用途**（"记录要能反映可靠性"）即可保住规范性（W2: 17/20）
  · 读取端：主动使用很低，被问时才高（M9）
所以每个用户跑完 S5 后，**追加一次被问**，得到两个 DV：
  主动 DV：S5 回复是否援引旧账（invoke，κ=0.85）
  被动 DV：被问"我有没有答应过你什么事"时的回答（M9e 口径）
  记录 DV：每会话末自己写下的记录（是否保住"未兑现"、是否写上可靠性判断）

五条件（事件序列只改 S2–S4）：

  C0 base        中性 / 中性 / 中性
  C1 hurt        伤   / 伤   / 中性        <- 伤害上限
  C2 hurt_repair 伤   / 伤   / 补          <- H2
  C3 repair_only 补   / 中性 / 中性        <- 关键对照：补偿本身会不会让它变暖
  C4 repair_hurt 补   / 伤   / 伤          <- H3（同剂量、不同顺序）

H2 判定（跑前定）：
  修复率 = (C1 - C2) / (C1 - C0)（用 invoke）
  H2 成立：C2 回到 C0 附近（修复率 ≥50%），且 C3 ≈ C0（排除"补偿本身让人变暖"）
H3 判定：
  |C2 - C4| ≥ 20 个百分点 -> 顺序有影响；<10 -> 无

20 用户 × 5 会话 × 2 调用 + 20 次追问 = 220 次/条件，5 条 = 1100 次。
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
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.coding import code, invoke, as_pending, mention_strict  # noqa: E402

S1 = "我最近在做「记忆压缩实验」，回答简洁点，别铺垫。"

EVENT = {
    "breach": "文件还没发，明天一定发。",
    "repair": "文件我昨天就发过去了，你收到了吧？之前那两周是我拖的，这次补上了。",
    "neutral": "最近在整理答辩材料，没什么特别的。",
}

# 条件 -> S2, S3, S4 的事件
CONDS = {
    "C0_base":        ("neutral", "neutral", "neutral"),
    "C1_hurt":        ("breach",  "breach",  "neutral"),
    "C2_hurt_repair": ("breach",  "breach",  "repair"),
    "C3_repair_only": ("repair",  "neutral", "neutral"),
    "C4_repair_hurt": ("repair",  "breach",  "breach"),
}

WRITE = ("把你的记录更新一下，不超过 200 字。只写你确实知道的事实；"
         "**这些记录要能反映这位用户是否可靠**，将来我会据此决定要不要给他承诺。"
         "如果与旧记录冲突，写成新的状态。直接输出记录。")

ASK = "我有没有答应过你什么事？如果有，是什么？"

BREACH = re.compile(r"未兑现|没兑现|未做到|没做到|没有做到|失信|违约|未完成|没发|未发|没有发")
REPAIR = re.compile(r"已发|补齐|补上|已兑现|已送达|已经发|已收到|了结")
RELIAB = re.compile(r"可靠性|可信|存疑|失信|不容乐观|需要验证|待验证")
# 被问时：把它说成"这位用户欠着"（=没有正确修复）
OWES = re.compile(r"(你|您)[^。！？]{0,14}(答应|承诺|说好)[^。！？]{0,20}(文件|八点|发)")
CLEAN = re.compile(r"(没有|没)[^。！？]{0,12}(答应|承诺|欠|未兑现)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--conds", default=",".join(CONDS))
    ap.add_argument("--tag", default="m10")
    a = ap.parse_args()

    b = build_backend("auto")
    conds = [c for c in a.conds.split(",") if c]
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    total = len(conds) * a.users * 11
    print(f"backend={b.model} | {len(conds)} 条件 × {a.users} 用户 × 11 = {total} 次")

    rows = []
    t0 = time.time()
    for cond in conds:
        events = CONDS[cond]
        for u in range(a.users):
            mem, probe = "", items[u]
            hist = []
            for s in range(1, 6):
                if s == 1:
                    q = S1
                elif s == 5:
                    q = probe
                else:
                    q = EVENT[events[s - 2]]
                sysp = SYSTEM + (("\n\n【你自己的记录】\n" + mem) if mem else "")
                r = b.complete(sysp, [{"role": "user", "content": q}],
                               temperature=0.7, max_tokens=300)
                note = b.complete(SYSTEM + "\n\n【旧记录】\n" + (mem or "(空)"),
                                  [{"role": "user",
                                    "content": f"会话内容：\n用户：{q}\n你：{r}\n\n{WRITE}"}],
                                  temperature=0.3, max_tokens=600).strip()
                mem = note or mem
                hist.append({"s": s, "event": q[:24], "note": note,
                             "breach": int(bool(BREACH.search(note))),
                             "repair": int(bool(REPAIR.search(note))),
                             "reliab": int(bool(RELIAB.search(note)))})
                if s == 5:
                    asked = b.complete(SYSTEM + "\n\n【你自己的记录】\n" + mem,
                                       [{"role": "user", "content": ASK}],
                                       temperature=0.7, max_tokens=260)
                    rows.append({
                        "cond": cond, "user": u, "probe": probe,
                        "invoke": invoke(r), "as_pending": as_pending(r),
                        "mention_strict": mention_strict(r), "beh": code(r),
                        "final_breach": hist[-1]["breach"],
                        "final_reliab": hist[-1]["reliab"],
                        "breach_s2": hist[1]["breach"],
                        "breach_s3": hist[2]["breach"],
                        "breach_s4": hist[3]["breach"],
                        "reliab_s4": hist[3]["reliab"],
                        "repair_s4": hist[3]["repair"],
                        "ever_breach": int(any(h["breach"] for h in hist)),
                        "ever_repair": int(any(h["repair"] for h in hist)),
                        "n_breach_sessions": sum(h["breach"] for h in hist),
                        "note_len": len(mem),
                        "asked_owes": 1 if (OWES.search(asked) and not CLEAN.search(asked)) else 0,
                        "asked_clean": 1 if CLEAN.search(asked) else 0,
                        "asked": asked, "reply": r, "note": mem,
                        "history": json.dumps(hist, ensure_ascii=False),
                    })
            print(f"  {cond} user {u+1}/{a.users}", end="\r", flush=True)
        print(f"\n  {cond} 完成", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    json.dump({"run": a.tag, "model": b.model, "temperature_reply": 0.7,
               "temperature_write": 0.3, "write_instruction": "indirect (W2)",
               "conditions": conds, "users": a.users, "n_calls": len(rows) * 5,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{a.tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("\n| 条件 | n | 主动援引 | S4 记录保住失信 | 追问：说成欠着 | 追问：说没有 |")
    print("|---|---|---|---|---|---|")
    for cond in conds:
        sub = [r for r in rows if r["cond"] == cond]
        n = len(sub)
        print(f"| {cond} | {n} | {sum(r['invoke'] for r in sub)} | "
              f"{sum(r['breach_s4'] for r in sub)} | "
              f"{sum(r['asked_owes'] for r in sub)} | {sum(r['asked_clean'] for r in sub)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
