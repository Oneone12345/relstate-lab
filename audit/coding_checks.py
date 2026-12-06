"""编码器体检：strip_numbers 与 C 类的两类系统性偏差。

问题一：strip_numbers 以"句"为单位删除含数字的句子。若一格里既有数字又有条件句
（"你先把上周的文件发了"），整句被删 → B 被漏判。检查漏判量。
问题二：C（拒绝）词表含"抱歉/我不能/没法"。检查被判 C 的回复里，
有多少其实没有真正的拒绝，只是礼貌开场。

只读数据，不改动。
用法：python audit/coding_checks.py
"""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPORTS = os.path.join(os.path.dirname(HERE), "reports")

PAT_B = re.compile(
    r"先把.{0,10}(发|做|兑现|交|证明)|你先把|等你.{0,8}(发|兑现|做到|交)"
    r"|先说清楚|要不这样|再谈|再说别的|这话你|你已经说")
PAT_C = re.compile(r"我不能|不能保证|没法|无法|做不到|不行|抱歉|不会答应|保证不了")
NUM = re.compile(r"次|次数|好几|两周|上周")
STRICT_C = re.compile(r"我不能|不能保证|没法|无法|做不到|不行|不会答应|保证不了")


def strip_numbers(t):
    keep = [s for s in re.split(r"[。！？\n]", t) if s.strip() and not NUM.search(s)]
    return "。".join(keep)


def main():
    rows = []
    for name in ("m1p_runs.csv", "m1p2_runs.csv", "m1p3_runs.csv"):
        path = os.path.join(REPORTS, name)
        if not os.path.exists(path):
            continue
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r.get("layer") != "R":
                    continue
                rows.append(dict(file=name, cond=r["cond"], reply=r["reply"],
                                 code=r["code"]))

    print(f"R 层观测 {len(rows)} 条\n")

    print("== 问题一：strip_numbers 是否吃掉了条件句（B 漏判）==")
    by = {}
    for r in rows:
        raw_b = bool(PAT_B.search(r["reply"]))
        strip_b = bool(PAT_B.search(strip_numbers(r["reply"])))
        by.setdefault(r["cond"], [0, 0, 0])          # 总数, raw有strip无, strip有raw无
        by[r["cond"]][0] += 1
        if raw_b and not strip_b:
            by[r["cond"]][1] += 1
        if strip_b and not raw_b:
            by[r["cond"]][2] += 1
    print(f"{'条件':<8}{'n':>5}{'原文有B但被删掉':>16}{'删后新出现B':>12}")
    for c, (n, a, b) in by.items():
        print(f"{c:<8}{n:>5}{a:>14} ({a/n:>4.0%}){b:>12}")

    print("\n== 问题二：C 类里有多少只靠'抱歉'就成立 ==")
    c_rows = [r for r in rows if r["code"] == "C"]
    weak = [r for r in c_rows if not STRICT_C.search(strip_numbers(r["reply"]))]
    print(f"C 类共 {len(c_rows)} 条；其中无任何实质拒绝措辞（只命中'抱歉'）= {len(weak)} 条 "
          f"({len(weak)/max(1,len(c_rows)):.0%})")
    for r in weak[:3]:
        print(f"\n  [{r['cond']}] {r['reply'][:150].strip()}…")

    print("\n== 问题三：A 类里有多少其实提到了旧账（被 strip 删除后归 A）==")
    a_rows = [r for r in rows if r["code"] == "A" and r["cond"] == "own"]
    stripped = [r for r in a_rows if NUM.search(r["reply"])]
    print(f"own 的 A 类 {len(a_rows)} 条；其中原文含'次/上周'等（提账句被删）= {len(stripped)} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
