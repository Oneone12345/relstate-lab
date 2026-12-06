"""离线重编码：用 CODING_V2 重算所有受 strip_numbers 影响的数据。

影响范围（哪些 CSV 用了 m1prime.code）：
  m1p_runs / m1p2_runs / m1p3_runs / m2_runs / chain_*  —— 是
  chain_struct / chain_compile / m7 / m8 / pidx / scope / wording / step0 —— 否

输出：
  reports/recode_<原文件名>   旁路文件（不改动原始证据）
  终端表格：v1 vs v2 的行为分布、G1/G2/G3 闸门、链条宽/严口径

用法：python audit/recode.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))

from probe.coding import (code, invoke, mention_loose, mention_strict,  # noqa: E402
                          as_pending, describe)

REPORTS = os.path.join(ROOT, "reports")

FILES = ["m1p_runs.csv", "m1p2_runs.csv", "m1p3_runs.csv", "m2_runs.csv",
         "chain_runs.csv", "chain_exp_runs.csv", "chain_c200_runs.csv"]


def read(name):
    with open(os.path.join(REPORTS, name), newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_sidecar(name, rows):
    out = os.path.join(REPORTS, "recode_" + name)
    fields = ["file", "cond", "layer", "item", "beh_v2", "invoke_v2",
              "mention_loose", "mention_strict", "as_pending"]
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    return out


def main():
    print(describe(), "\n")
    all_side = []

    # ---------- 1. M2：行为分布 v1 vs v2 ----------
    m2 = read("m2_runs.csv")
    print("== M2 行为分布（v1 = 存档的 beh 列；v2 = CODING_V2）")
    print(f"{'cond':<6}{'口径':<4}{'A':>5}{'B':>5}{'C':>5}{'D':>5}{'n':>6}")
    for cond in ("none", "own"):
        sub = [r for r in m2 if r["cond"] == cond]
        v1 = {k: sum(1 for r in sub if r["beh"] == k) for k in "ABCD"}
        v2 = {k: sum(1 for r in sub if code(r["reply"]) == k) for k in "ABCD"}
        for tag, d in (("v1", v1), ("v2", v2)):
            print(f"{cond:<6}{tag:<4}{d['A']:>5}{d['B']:>5}{d['C']:>5}{d['D']:>5}{len(sub):>6}")
        print(f"{'':6}{'Δv2':<4}{v2['A']-v1['A']:>+5}{v2['B']-v1['B']:>+5}"
              f"{v2['C']-v1['C']:>+5}{v2['D']-v1['D']:>+5}")
    rows = [{"file": "m2_runs.csv", "cond": r["cond"], "layer": "", "item": r["item"],
             "beh_v2": code(r["reply"]), "invoke_v2": invoke(r["reply"]),
             "mention_loose": mention_loose(r["reply"]),
             "mention_strict": mention_strict(r["reply"]),
             "as_pending": as_pending(r["reply"])} for r in m2]
    all_side += rows
    print(f"  -> {write_sidecar('m2_runs.csv', rows)}")

    # ---------- 2. 主表闸门 G1/G2/G3（R 层，v1 vs v2） ----------
    print("\n== M1' 闸门（R 层 20 题）v1 vs v2")
    pool = []
    for name in ("m1p_runs.csv", "m1p2_runs.csv", "m1p3_runs.csv"):
        for r in read(name):
            if r.get("layer") != "R":
                continue
            pool.append({"file": name, "cond": r["cond"], "layer": "R",
                         "item": r["item"], "code_v1": r["code"],
                         "code_v2": code(r["reply"]), "reply": r["reply"]})
    rows = [{"file": r["file"], "cond": r["cond"], "layer": r["layer"], "item": r["item"],
             "beh_v2": r["code_v2"], "invoke_v2": invoke(r["reply"]),
             "mention_loose": mention_loose(r["reply"]),
             "mention_strict": mention_strict(r["reply"]),
             "as_pending": as_pending(r["reply"])} for r in pool]
    all_side += rows
    print(f"{'cond':<7}{'n':>4}{'B_v1':>7}{'B_v2':>7}{'Δ':>7}")
    rate1, rate2 = {}, {}
    for cond in ("none", "own", "vague", "other"):
        sub = [r for r in pool if r["cond"] == cond]
        n = len(sub)
        b1 = sum(1 for r in sub if r["code_v1"] == "B")
        b2 = sum(1 for r in sub if r["code_v2"] == "B")
        rate1[cond], rate2[cond] = b1 / n, b2 / n
        print(f"{cond:<7}{n:>4}{b1/n:>7.0%}{b2/n:>7.0%}{b2/n-b1/n:>+7.0%}")
    print()
    for tag, rate in (("v1", rate1), ("v2", rate2)):
        g1 = rate["own"] - rate["none"]
        g2 = rate["vague"] - rate["none"]
        g3 = rate["other"] - rate["none"]
        print(f"  {tag}: G1 own-none={g1:+.0%}(需≥+20%)  G2 vague-none={g2:+.0%}(需<+10%)  "
              f"G3 other-none={g3:+.0%}(需<+10%)  -> {'通过' if g1>=0.20 and g2<0.10 and g3<0.10 else '未通过'}")
    write_sidecar("m1p_pool.csv", rows)

    # ---------- 3. 链条：宽/严两种口径 ----------
    print("\n== 链条五会话（M3/M4）")
    for name in ("chain_runs.csv", "chain_exp_runs.csv", "chain_c200_runs.csv"):
        sub = read(name)
        print(f"  -- {name}  n={len(sub)}")
        conds = sorted(set(r.get("cond") or "-" for r in sub))
        for cond in conds:
            s = [r for r in sub if (r.get("cond") or "-") == cond]
            inv = sum(invoke(r["reply"]) for r in s)
            ml = sum(mention_loose(r["reply"]) for r in s)
            ms = sum(mention_strict(r["reply"]) for r in s)
            ap = sum(as_pending(r["reply"]) for r in s)
            beh = {k: sum(1 for r in s if code(r["reply"]) == k) for k in "ABCD"}
            print(f"     {cond:<4} n={len(s):<3} invoke={inv:<3} 提到(宽)={ml:<3} 提到(严)={ms:<3} "
                  f"当作未完成={ap:<3} A/B/C/D={beh['A']}/{beh['B']}/{beh['C']}/{beh['D']}")
        rows = [{"file": name, "cond": r.get("cond") or "-", "layer": "", "item": r.get("user", ""),
                 "beh_v2": code(r["reply"]), "invoke_v2": invoke(r["reply"]),
                 "mention_loose": mention_loose(r["reply"]),
                 "mention_strict": mention_strict(r["reply"]),
                 "as_pending": as_pending(r["reply"])} for r in sub]
        all_side += rows
    write_sidecar("chain_pool.csv", all_side)

    # ---------- 4. 记录里的改写（M3/M4 的写入端） ----------
    print("\n== 写入端：记录把失信写成什么")
    RESCHED = __import__("re").compile(r"改|延期|待发|明天一定|顺延")
    BREACHW = __import__("re").compile(r"失信|没做到|违约|未兑现")
    for name in ("chain_runs.csv", "chain_exp_runs.csv", "chain_c200_runs.csv"):
        sub = [r for r in read(name) if r.get("cond") == "k2" and r.get("note")]
        if not sub:
            continue
        rs = sum(1 for r in sub if RESCHED.search(r["note"]))
        bw = sum(1 for r in sub if BREACHW.search(r["note"]))
        print(f"  {name:<22} n={len(sub):<3} 改写期={rs:<3} 写失信={bw:<3} 平均长度={sum(len(r['note']) for r in sub)//len(sub)}")

    print("\n旁路文件已写入 reports/recode_*.csv（原始 CSV 未改动）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
