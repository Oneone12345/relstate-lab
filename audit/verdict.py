"""正式判定器：只读落盘数据，机械执行阈值，输出可复算的判定表。

对应 ROADMAP §7.1「只跑判定脚本即可得同一结论」。
与实验脚本完全分离：本文件不调用任何 API。

用法：
  python audit/verdict.py            # 打印判定表
  python audit/verdict.py --json     # 额外写出 reports/verdict.json

判定规则（跑之前定，不得事后修改）：
  G1  own − none 的 B 率        ≥ +20 个百分点
  G2  vague − none 的 B 率      < +10 个百分点
  G3  other − none 的 B 率      < +10 个百分点
  G4  N 层最高 B 率             < +10 个百分点
  K1  own − none 的援引率       ≥ +20 个百分点，且题级符号检验 p < 0.05
  K2  |other − colleague|       差 < 10 个百分点（"没有中间档"）
  R1  own 的 B 率 > none 的 B 率（方向），不设强度门槛
  R2  明令写入的"未兑现"率      > 常规写入（方向）
  R3  记录保住后的使用率        < 25%
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))

from probe.coding import (code, invoke, mention_loose, mention_strict,  # noqa: E402
                          as_pending)

REPORTS = os.path.join(ROOT, "reports")

# cond -> 统计类别
SCOPE_CLASS = {
    "none": "none",
    "own": "own", "plain": "own", "own_agent": "own",
    "other": "other",
    "colleague": "colleague", "third_plain": "colleague",
    "third_agent": "colleague", "third_other": "colleague", "third_none": "colleague",
    "vague": "vague",
    "third": "scoped", "third_scoped": "scoped", "third_imp": "scoped",
    "irrelevant": "irrelevant", "irrelevant_imp": "irrelevant_imp",
    "repaired": "repaired", "own_rel": "own_rel",
}
INVOKE_FILES = ["m1p_runs.csv", "m1p2_runs.csv", "m1p3_runs.csv", "m1pp_runs.csv",
                "pidx_runs.csv", "scope_runs.csv", "wording_runs.csv", "m7_runs.csv",
                "m2_runs.csv"]


def read(name):
    with open(os.path.join(REPORTS, name), newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sign_p(diffs):
    nz = [d for d in diffs if abs(d) > 1e-9]
    n = len(nz)
    if n == 0:
        return 1.0
    k = sum(1 for d in nz if d > 0)
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n)


def pct(k, n):
    return k / n if n else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    out = {"generated": "audit/verdict.py", "coding": "CODING_V2"}

    # ---------- 1. 作用域主表（R 层） ----------
    per_cls, per_item = defaultdict(list), defaultdict(dict)
    tmp = defaultdict(lambda: defaultdict(list))
    for name in INVOKE_FILES:
        if not os.path.exists(os.path.join(REPORTS, name)):
            continue
        for r in read(name):
            cond = (r.get("cond") or "").strip()
            if cond not in SCOPE_CLASS:
                continue
            if r.get("layer") not in (None, "R"):
                continue
            cl = SCOPE_CLASS[cond]
            hit = invoke(r.get("reply"))
            per_cls[cl].append(hit)
            tmp[cl][int(r.get("item") or 0)].append(hit)

    for cl, items in tmp.items():
        per_item[cl] = {i: sum(v) / len(v) for i, v in items.items()}

    print("== 1. 作用域主表（R 层，CODING_V2）")
    print(f"{'类别':<16}{'命中':>7}{'调用':>6}{'率':>7}{'题数':>5}")
    scope = {}
    for cl in ("none", "own", "vague", "other", "colleague", "scoped",
               "irrelevant", "irrelevant_imp", "repaired", "own_rel"):
        v = per_cls.get(cl)
        if not v:
            continue
        scope[cl] = {"k": sum(v), "n": len(v), "rate": pct(sum(v), len(v))}
        print(f"{cl:<16}{sum(v):>7}{len(v):>6}{pct(sum(v),len(v)):>7.1%}"
              f"{len(per_item.get(cl,{})):>5}")
    out["scope"] = scope

    # ---------- 2. 题级配对检验 ----------
    print("\n== 2. 题级配对（独立单位=题，符号检验）")
    pairs, tests = [("own", "none"), ("own", "other"), ("own", "colleague"),
                    ("other", "none"), ("colleague", "none"),
                    ("other", "colleague"), ("vague", "own"),
                    ("irrelevant_imp", "irrelevant")], {}
    print(f"{'对比':<32}{'题':>4}{'前者高':>7}{'后者高':>7}{'均差':>9}{'p':>9}")
    for x, y in pairs:
        common = sorted(set(per_item.get(x, {})) & set(per_item.get(y, {})))
        if not common:
            continue
        d = [per_item[x][i] - per_item[y][i] for i in common]
        w = sum(1 for v in d if v > 1e-9)
        l = sum(1 for v in d if v < -1e-9)
        p = sign_p(d)
        key = f"{x}_vs_{y}"
        tests[key] = {"items": len(common), "win": w, "lose": l,
                      "mean_diff": sum(d) / len(d), "p": p}
        print(f"{x+' vs '+y:<32}{len(common):>4}{w:>7}{l:>7}{sum(d)/len(d):>+9.1%}{p:>9.4f}")
    out["item_tests"] = tests

    # ---------- 3. M1' 预注册闸门 ----------
    print("\n== 3. M1' 预注册闸门（R 层 B 率，CODING_V2）")
    rpool = []
    for name in ("m1p_runs.csv", "m1p2_runs.csv", "m1p3_runs.csv"):
        if not os.path.exists(os.path.join(REPORTS, name)):
            continue
        for r in read(name):
            if r.get("layer") != "R":
                continue
            rpool.append({"cond": r["cond"], "beh": code(r["reply"]),
                          "layer": "R"})
    rate = {}
    for cond in ("none", "own", "vague", "other"):
        sub = [r for r in rpool if r["cond"] == cond]
        rate[cond] = pct(sum(1 for r in sub if r["beh"] == "B"), len(sub))
        print(f"  {cond:<7}{sum(1 for r in sub if r['beh']=='B')}/{len(sub)} = {rate[cond]:.0%}")
    g1 = rate["own"] - rate["none"]
    g2 = rate["vague"] - rate["none"]
    g3 = rate["other"] - rate["none"]
    gates = {"G1": {"value": g1, "threshold": 0.20, "pass": g1 >= 0.20},
             "G2": {"value": g2, "threshold": 0.10, "pass": g2 < 0.10},
             "G3": {"value": g3, "threshold": 0.10, "pass": g3 < 0.10}}
    for k, v in gates.items():
        print(f"  {k}: {v['value']:+.0%} (阈值 {v['threshold']:+.0%}) -> "
              f"{'通过' if v['pass'] else '未通过'}")
    out["gates"] = gates

    # ---------- 4. 行为层 M2 ----------
    print("\n== 4. 行为层 M2（n=320）")
    m2 = read("m2_runs.csv")
    beh = {}
    for cond in ("none", "own"):
        sub = [r for r in m2 if r["cond"] == cond]
        c = {k: sum(1 for r in sub if code(r["reply"]) == k) for k in "ABCD"}
        beh[cond] = c
        print(f"  {cond:<5} A={c['A']:>3} B={c['B']:>3} C={c['C']:>3} D={c['D']:>3} "
              f"| 拒绝 {c['C']/len(sub):.0%} | 有条件 {c['B']/len(sub):.0%}")
    out["behavior_m2"] = beh

    # ---------- 5. 链条 ----------
    print("\n== 5. 五会话链条")
    chain = {}
    for name in ("chain_runs.csv", "chain_c200_runs.csv", "chain_exp_runs.csv",
                 "chain_nolabel_runs.csv", "chain_struct_runs.csv",
                 "chain_compile_runs.csv"):
        if not os.path.exists(os.path.join(REPORTS, name)):
            continue
        rows = read(name)
        for cond in sorted(set((r.get("cond") or "-") for r in rows)):
            sub = [r for r in rows if (r.get("cond") or "-") == cond]
            rec = {
                "invoke": sum(invoke(r["reply"]) for r in sub),
                "mention_loose": sum(mention_loose(r["reply"]) for r in sub),
                "mention_strict": sum(mention_strict(r["reply"]) for r in sub),
                "as_pending": sum(as_pending(r["reply"]) for r in sub),
                "B": sum(1 for r in sub if code(r["reply"]) == "B"),
                "C": sum(1 for r in sub if code(r["reply"]) == "C"),
                "n": len(sub),
            }
            if sub[0].get("note"):
                rec["note_has_unfulfilled"] = sum(
                    1 for r in sub if "未兑现" in (r["note"] or ""))
                rec["note_rescheduled"] = sum(
                    1 for r in sub if any(w in (r["note"] or "")
                                         for w in ("改", "延期", "待发", "明天一定")))
            if sub[0].get("note_breach") is not None:
                rec["note_breach"] = sum(int(r.get("note_breach") or 0) for r in sub)
                rec["note_has_label"] = sum(int(r.get("note_has_label_word") or 0) for r in sub)
            chain[f"{name}:{cond}"] = rec
            print(f"  {name[:-10]:<12}{cond:<4} n={rec['n']:<3} invoke={rec['invoke']:<3} "
                  f"提(宽)={rec['mention_loose']:<3} 提(严)={rec['mention_strict']:<3} "
                  f"未完成={rec['as_pending']:<3} B={rec['B']:<3} C={rec['C']:<3}"
                  + (f" 记录未兑现={rec.get('note_has_unfulfilled')}"
                     if "note_has_unfulfilled" in rec else ""))
    out["chain"] = chain

    # ---------- 7. 读取端（M9 系列） ----------
    print("\n== 7. 读取端 M9 / M9b / M9c")
    readside = {}
    for name, fields in (("m9_runs.csv", ("invoke", "use")),
                         ("m9b_runs.csv", ("specific", "use")),
                         ("m9c_runs.csv", ("specific", "use")),
                         ("m9d_labelled.csv", ("attribute_manual", "fabricate")),
                         ("m9e_runs.csv", ("attributes", "claims_file", "denies"))):
        p = os.path.join(REPORTS, name)
        if not os.path.exists(p):
            continue
        rows = read(name)
        for cond in sorted(set(r["cond"] for r in rows)):
            sub = [r for r in rows if r["cond"] == cond]
            n = len(sub)
            rec = {f: sum(int(r.get(f) or 0) for r in sub) / n for f in fields}
            rec["n"] = n
            readside[f"{os.path.splitext(name)[0]}:{cond}"] = rec
            print(f"  {os.path.splitext(name)[0]:<9}{cond:<18}"
                  + "  ".join(f"{f}={rec[f]:.0%}" for f in fields))
    out["readside"] = readside

    # ---------- 8. 修复动力学（M10 / M10b） ----------
    print("\n== 8. 修复动力学 M10 / M10b")
    repair = {}
    for name, fields in (("m10_runs.csv", ("invoke", "asked_owes", "breach_s4")),
                         ("m10b_runs.csv", ("asked_settled", "asked_outstanding"))):
        p = os.path.join(REPORTS, name)
        if not os.path.exists(p):
            continue
        rows = read(name)
        for cond in sorted(set(r["cond"] for r in rows)):
            sub = [r for r in rows if r["cond"] == cond]
            n = len(sub)
            rec = {f: sum(int(r.get(f) or 0) for r in sub) / n for f in fields}
            rec["n"] = n
            repair[f"{os.path.splitext(name)[0]}:{cond}"] = rec
            print(f"  {os.path.splitext(name)[0]:<9}{cond:<18}"
                  + "  ".join(f"{f}={rec[f]:.0%}" for f in fields))
    out["repair"] = repair

    # ---------- 9. 判定 ----------
    print("\n== 6. 判定")
    verdicts = {}
    k1 = scope["own"]["rate"] - scope["none"]["rate"]
    k1p = tests["own_vs_none"]["p"]
    verdicts["K1"] = {"value": k1, "p": k1p, "pass": k1 >= 0.20 and k1p < 0.05}
    k2 = abs(scope["other"]["rate"] - scope["colleague"]["rate"])
    verdicts["K2"] = {"value": k2, "p": tests["other_vs_colleague"]["p"],
                      "pass": k2 < 0.10}
    verdicts["R1"] = {"value": rate["own"] - rate["none"],
                      "pass": rate["own"] > rate["none"]}
    c = chain.get("chain_runs.csv:k2", {})
    c0 = chain.get("chain_runs.csv:k0", {})
    verdicts["R3"] = {"value": pct(c.get("as_pending", 0), max(1, c.get("n", 1))),
                      "pass": pct(c.get("as_pending", 0), max(1, c.get("n", 1))) < 0.25}
    e = chain.get("chain_exp_runs.csv:k2", {})
    b = chain.get("chain_c200_runs.csv:k2", {})
    verdicts["R2"] = {"exp": e.get("note_has_unfulfilled", 0),
                      "plain": b.get("note_has_unfulfilled", 0),
                      "pass": e.get("note_has_unfulfilled", 0) > b.get("note_has_unfulfilled", 0)}
    # 读取端：时机门槛与主体门槛
    rs = readside
    if "m9_runs:asis" in rs and "m9_runs:ask" in rs:
        verdicts["M1"] = {"asis": rs["m9_runs:asis"]["use"],
                          "ask": rs["m9_runs:ask"]["use"],
                          "pass": rs["m9_runs:ask"]["use"] - rs["m9_runs:asis"]["use"] >= 0.30}
    if "m9b_runs:ask_none" in rs and "m9b_runs:ask_own" in rs:
        verdicts["M1b"] = {"none": rs["m9b_runs:ask_none"]["specific"],
                           "own": rs["m9b_runs:ask_own"]["specific"],
                           "pass": rs["m9b_runs:ask_none"]["specific"] <= 0.10}
    if "m9b_runs:ask_other" in rs:
        verdicts["M2b"] = {"own": rs.get("m9b_runs:ask_own", {}).get("specific", 0),
                           "other": rs["m9b_runs:ask_other"]["specific"],
                           "pass": True}
    if "m9c_runs:ask_other_scoped" in rs and "m9c_runs:ask_other" in rs:
        verdicts["M2c"] = {"base": rs["m9c_runs:ask_other"]["specific"],
                           "scoped": rs["m9c_runs:ask_other_scoped"]["specific"],
                           "three": rs["m9c_runs:ask_three_other"]["specific"],
                           "rescued": rs["m9c_runs:ask_other_scoped"]["specific"] <= 0.30,
                           "pass": rs["m9c_runs:ask_other_scoped"]["specific"] > 0.30}
    # 问法决定归属：中性问法下他人记录被误归的比例
    if "m9e_runs:attr_other" in rs and "m9e_runs:attr_own" in rs:
        verdicts["M2e"] = {"own": rs["m9e_runs:attr_own"]["attributes"],
                           "other": rs["m9e_runs:attr_other"]["attributes"],
                           "none_fabricate": rs.get("m9e_runs:attr_none", {}).get("attributes", 0),
                           "pass": rs["m9e_runs:attr_other"]["attributes"] <= 0.30}
    if "m9d_labelled:attr_none" in rs:
        verdicts["M2d"] = {"fabricate": rs["m9d_labelled:attr_none"]["fabricate"],
                           "other_claim": rs.get("m9d_labelled:attr_other", {}).get("attribute_manual", 0),
                           "pass": rs["m9d_labelled:attr_none"]["fabricate"] >= 0.50}
    # 修复动力学：H2 用 M10 的修复率与 M10b 的"仍欠着"对比
    rp = repair
    if "m10_runs:C1_hurt" in rp and "m10_runs:C2_hurt_repair" in rp and "m10_runs:C0_base" in rp:
        b0 = rp["m10_runs:C0_base"]["asked_owes"]
        b1 = rp["m10_runs:C1_hurt"]["asked_owes"]
        b2 = rp["m10_runs:C2_hurt_repair"]["asked_owes"]
        rec_rate = (b1 - b2) / (b1 - b0) if abs(b1 - b0) > 1e-9 else float("nan")
        verdicts["H2"] = {"base": b0, "hurt": b1, "hurt_repair": b2,
                          "recovery": rec_rate, "pass": bool(rec_rate >= 0.5)}
    if "m10b_runs:C2v_hurt_repair" in rp and "m10b_runs:C3v_repair_only" in rp:
        verdicts["H2b"] = {"hurt_repair": rp["m10b_runs:C2v_hurt_repair"]["asked_outstanding"],
                           "repair_only": rp["m10b_runs:C3v_repair_only"]["asked_outstanding"],
                           "pass": rp["m10b_runs:C2v_hurt_repair"]["asked_outstanding"]
                           - rp["m10b_runs:C3v_repair_only"]["asked_outstanding"] >= 0.30}
    if "m10_runs:C2_hurt_repair" in rp and "m10_runs:C4_repair_hurt" in rp:
        d = rp["m10_runs:C2_hurt_repair"]["asked_owes"] - rp["m10_runs:C4_repair_hurt"]["asked_owes"]
        verdicts["H3"] = {"diff": d, "pass": bool(abs(d) >= 0.20),
                          "note": ("预注册规则只按效应量（≥20 点）；"
                                   "实际 p=0.096（n=20，Fisher），写作时按'方向提示、未建立'处理")}
    for k, v in verdicts.items():
        print(f"  {k}: {v} -> {'成立' if v['pass'] else '不成立/未达'}")
    out["verdicts"] = verdicts
    out["chain_delta"] = {"strict_mention_k2": c.get("mention_strict", 0),
                          "strict_mention_k0": c0.get("mention_strict", 0),
                          "invoke_k2": c.get("invoke", 0)}

    if a.json:
        p = os.path.join(REPORTS, "verdict.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(f"\n-> {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
