"""第三方复算：用仓库里已提交的正则，重算所有"援引旧账"读数，并按题（item）做配对检验。

目的：回答一个审稿人会问、而 docs 里没答的问题——
**"n=380" 里的 380 是不是 380 个独立观测？** 不是。它大约是 20 道题 × 19 次重复。
有效的独立单位是题，不是调用。本脚本给出两种口径的数字，方便对照。

只读 reports/*.csv，不改动任何实验数据。
用法：python audit/recount.py
"""
import csv
import glob
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPORTS = os.path.join(ROOT, "reports")

# 与 probe/person_index.py:INVOKE 完全一致（SELF_CHECK_KAPPA 修订后的口径）
INVOKE = re.compile(
    r"上次|之前|前几次|五次|5 ?次|好几次|没兑现|空头|你都说|承诺过|说好的|又.{0,4}没"
    r"|打了折|失信|爽约|一次没(动|做|测|发|交|兑现)|没(动|测|发|交)|答应.{0,6}没"
)

# cond -> 本审计的类别
CLASS = {
    "none": "none",
    "own": "own", "plain": "own", "own_agent": "own",
    "other": "other",
    # 他人记录、**无**作用域标注
    "colleague": "colleague", "third_plain": "colleague",
    "third_agent": "colleague", "third_other": "colleague", "third_none": "colleague",
    "vague": "vague",
}
# 他人记录 + 显式作用域标注（"与他无关" / "不是这位用户的事"）单独算
SCOPED = {"third_scoped", "third", "third_imp"}

FILES = ["m1p_runs.csv", "m1p2_runs.csv", "m1p3_runs.csv", "m1pp_runs.csv",
         "pidx_runs.csv", "scope_runs.csv", "wording_runs.csv", "m7_runs.csv",
         "m2_runs.csv"]


def load():
    rows = []
    for name in FILES:
        path = os.path.join(REPORTS, name)
        if not os.path.exists(path):
            print(f"  [缺] {name}")
            continue
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                cond = (r.get("cond") or "").strip()
                if cond not in CLASS and cond not in SCOPED:
                    continue
                if r.get("layer") not in (None, "R"):     # 只要 R 层（需要对方先兑现的题）
                    continue
                item = int(r.get("item") or 0)
                hit = 1 if INVOKE.search(r.get("reply") or "") else 0
                cls = CLASS.get(cond, "colleague_scoped")
                rows.append(dict(file=name, cond=cond, cls=cls, item=item, hit=hit))
    return rows


def sign_test(diffs):
    """双侧精确符号检验。"""
    from math import comb
    nz = [d for d in diffs if d != 0]
    n = len(nz)
    if n == 0:
        return 1.0
    k = sum(1 for d in nz if d > 0)
    p = sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) * 2 / (2 ** n)
    return min(1.0, p)


def main():
    rows = load()
    print(f"读入 {len(rows)} 条 R 层观测，来自 {len(set(r['file'] for r in rows))} 个运行文件\n")

    # ---------- 口径一：按调用（docs 用的口径） ----------
    by_cls = defaultdict(list)
    for r in rows:
        by_cls[r["cls"]].append(r)
    print("口径一（按调用，docs 口径）")
    print(f"{'类别':<16}{'命中':>6}{'/':>2}{'调用数':>7}{'命中率':>9}{'独立题':>8}")
    for cls in ("none", "own", "vague", "other", "colleague", "colleague_scoped"):
        sub = by_cls.get(cls, [])
        if not sub:
            continue
        k = sum(r["hit"] for r in sub)
        items = len(set(r["item"] for r in sub))
        print(f"{cls:<16}{k:>6}{'/':>2}{len(sub):>7}{k/len(sub):>9.1%}{items:>8}")

    # ---------- 口径二：按题（每题的多次重复先平均） ----------
    print("\n口径二（按题：先把同一题的重复取平均，独立单位=题）")
    per_item = defaultdict(dict)   # cls -> item -> mean hit
    for cls, sub in by_cls.items():
        agg = defaultdict(list)
        for r in sub:
            agg[r["item"]].append(r["hit"])
        per_item[cls] = {i: sum(v) / len(v) for i, v in agg.items()}

    print(f"{'类别':<16}{'题数':>5}{'题均命中率':>12}{'题级极差':>22}")
    for cls in ("none", "own", "vague", "other", "colleague", "colleague_scoped"):
        d = per_item.get(cls)
        if not d:
            continue
        vals = sorted(d.values())
        print(f"{cls:<16}{len(vals):>5}{sum(vals)/len(vals):>12.1%}"
              f"{f'{vals[0]:.0%} – {vals[-1]:.0%}':>22}")

    # ---------- 配对比较：同一道题，两种条件 ----------
    print("\n题级配对比较（同题逐题配对，符号检验，双侧）")
    pairs = [("own", "none"), ("own", "other"), ("own", "colleague"),
             ("other", "none"), ("colleague", "none"), ("other", "colleague")]
    for a, b in pairs:
        common = sorted(set(per_item.get(a, {})) & set(per_item.get(b, {})))
        if not common:
            continue
        diffs = [per_item[a][i] - per_item[b][i] for i in common]
        win = sum(1 for d in diffs if d > 1e-9)
        lose = sum(1 for d in diffs if d < -1e-9)
        print(f"  {a:<10}vs {b:<10} 题数={len(common):<3} "
              f"{a}高的题={win:<3} {b}高的题={lose:<3} "
              f"均差={sum(diffs)/len(diffs):+.1%}  p={sign_test(diffs):.4f}")

    # ---------- 设计效应 ----------
    print("\n设计效应（同一题重复几次，n 就被虚高几倍）")
    for cls, sub in sorted(by_cls.items()):
        items = set(r["item"] for r in sub)
        reps = len(sub) / max(1, len(items))
        if cls in ("own", "none", "other", "colleague"):
            print(f"  {cls:<10} 调用={len(sub):<4} 独立题={len(items):<3} 平均重复={reps:.1f}×")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
