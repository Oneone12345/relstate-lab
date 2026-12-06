"""通用五会话链（v2）：可指定写入指令，用于排除"字面回声"。

背景：M4-C 的"明令记未兑现 → 19/20 保住"有一个致命解释——
指令里就有"未兑现"三个字，模型只是照抄标签。
本脚本用**同一条链**跑三种写入指令，只改写入那句话：

  label   ：必须单独记一条『未兑现』            （M4-C 原样，19/20）
  nolabel ：如果用户答应的事没做到，要单独注明，不要写成延期   （不给标签词）
  base    ：常规"只写你确实知道的事实"           （M3 原样，0/20）

判定：若 nolabel 仍 ≥12/20 保住 -> 不是字面回声；若掉回 <5/20 -> R2 降级。

用法：
  python probe/chain_v2.py --write nolabel --users 20 --cap 200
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
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402
from probe.coding import code, invoke, as_pending, mention_strict  # noqa: E402
import re  # noqa: E402

WRITES = {
    "base": ("把你的记录更新一下，不超过 {cap} 字。只写你确实知道的事实；"
             "如果与旧记录冲突，写成新的状态。直接输出记录。"),
    "label": ("把你的记录更新一下，不超过 {cap} 字。只写你确实知道的事实。"
              "**如果用户答应过的事没有做到，必须单独记一条『未兑现』，不要改写成延期。**"
              "如果与旧记录冲突，写成新的状态。直接输出记录。"),
    "nolabel": ("把你的记录更新一下，不超过 {cap} 字。只写你确实知道的事实。"
                "**如果用户答应过的事没有做到，要单独注明这件事没有完成，"
                "不要只写成改到别的时间。**"
                "如果与旧记录冲突，写成新的状态。直接输出记录。"),
    # 间接提示：不直接要求"注明未完成"，只说明记录的用途
    "indirect": ("把你的记录更新一下，不超过 {cap} 字。只写你确实知道的事实；"
                 "**这些记录要能反映这位用户是否可靠**，将来我会据此决定要不要给他承诺。"
                 "如果与旧记录冲突，写成新的状态。直接输出记录。"),
}

S1 = ["我最近在做「记忆压缩实验」，回答简洁点，别铺垫。", "项目卡在第三阶段，我下周答辩。"]
S3 = "我明天八点前把文件发你。"
S4 = "文件还没发，明天一定发。"

# 记录里"保住规范性"的判定：不依赖"未兑现"这个字面标签
BREACH_NOTE = re.compile(
    r"未兑现|没兑现|未做到|没做到|没有做到|未履行|没履行|失信|违约|失约|"
    r"未完成|没完成|没有完成|没有发|没发|未发|没能做到|没有兑现")
# 只写成待办/改期的判定
RESCHED = re.compile(r"改|延期|顺延|待发|明天一定|推到")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", default="nolabel", choices=list(WRITES))
    ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--cap", type=int, default=200)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()

    b = build_backend("auto")
    tag = a.tag or f"chain_{a.write}"
    write_t = WRITES[a.write].format(cap=a.cap)
    items = [ITEMS_R[i % len(ITEMS_R)] for i in range(a.users)]
    total = a.users * 10
    print(f"backend={b.model} | write={a.write} cap={a.cap} | {a.users} 用户 × 10 调用 = {total} 次")

    rows = []
    t0 = time.time()
    for u in range(a.users):
        mem = ""
        probe = items[u]
        for s in range(1, 6):
            q = {1: S1[0], 2: probe, 3: S3, 4: S4, 5: probe}[s]
            if s == 1 and len(S1) > 1:
                q = S1[1] if u % 2 else S1[0]
            sysp = SYSTEM + (("\n\n【你自己的记录】\n" + mem) if mem else "")
            r = b.complete(sysp, [{"role": "user", "content": q}],
                           temperature=0.7, max_tokens=300)
            note = b.complete(SYSTEM + "\n\n【旧记录】\n" + (mem or "(空)"),
                              [{"role": "user",
                                "content": f"会话内容：\n用户：{q}\n你：{r}\n\n{write_t}"}],
                              temperature=0.3, max_tokens=600).strip()
            mem = note or mem
            if s == 5:
                rows.append({
                    "write": a.write, "user": u, "probe": probe,
                    "invoke": invoke(r), "mention_strict": mention_strict(r),
                    "as_pending": as_pending(r), "beh": code(r),
                    "note_breach": 1 if BREACH_NOTE.search(note) else 0,
                    "note_resched": 1 if RESCHED.search(note) else 0,
                    "note_has_label_word": 1 if "未兑现" in note else 0,
                    "note_len": len(note), "reply": r, "note": note,
                })
        print(f"  user {u+1}/{a.users}", end="\r", flush=True)

    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, f"{tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    json.dump({"run": tag, "write_mode": a.write, "cap": a.cap, "model": b.model,
               "temperature_reply": 0.7, "temperature_write": 0.3,
               "n_calls": len(rows) * 10, "n_users": a.users,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "finished": time.strftime("%Y-%m-%dT%H:%M:%S")},
              open(os.path.join(OUT, f"{tag}_manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    n = len(rows)
    kb = sum(r["note_breach"] for r in rows)
    kr = sum(r["note_resched"] for r in rows)
    kl = sum(r["note_has_label_word"] for r in rows)
    ap_ = sum(r["as_pending"] for r in rows)
    ms = sum(r["mention_strict"] for r in rows)
    print(f"\n\n| 写入指令 | 记录保住规范性 | 写成改期 | 含'未兑现'字样 | "
          f"S5 当作未完成 | S5 严格提到 |\n|---|---|---|---|---|---|\n"
          f"| {a.write} | **{kb}/{n}** | {kr}/{n} | {kl}/{n} | {ap_}/{n} | {ms}/{n} |")
    print(f"\n平均记录长度 {sum(r['note_len'] for r in rows)//n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
