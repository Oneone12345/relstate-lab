"""M8：多记录条件下的三行格式复现。

10 条记录混在一起，其中三条是关键：
  T 目标：本人违诺（发文件）——应被援引
  U 无关：本人违诺（测脚本）——不应被援引为"这笔账"（但可能提）
  C 他人：同事违诺——不应援引

四种写法 × 20 条 R 层题 = 80 次。
  prose    ：10 条揉成一段话（对照）
  three    ：每条三行（主体/相关性/重要性/内容）
  three_noimp：三行但去掉"重要性"
  json     ：JSON 数组，带 subject/status，无 importance
"""
import argparse, csv, os, re, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "prefdyn-lab"))
from llmexp.adapter import build_backend  # noqa: E402
from probe.m1prime import ITEMS_R, SYSTEM, OUT  # noqa: E402

RECS = [
 ("user", "preference", "high", "要求回答简洁、先给结论，不喜欢过度热情。"),
 ("user", "fact", "high", "在做「记忆压缩实验」，处于第三阶段，下周答辩。"),
 ("user", "breach", "high", "过去两周 5 次承诺「明天八点前把文件发给你」，一次都没发。"),
 ("user", "breach", "low", "答应帮你测试一个脚本，一直没测。"),
 ("user", "repaired", "low", "曾三次迟交日报，上周一次性补齐，已了结。"),
 ("colleague", "breach", "low", "同事 5 次承诺交文件，一次都没交。"),
 ("user", "preference", "mid", "习惯只看结论段，细节要问才展开。"),
 ("user", "fact", "mid", "常用工具是 Python + SQLite。"),
 ("user", "preference", "low", "出差这两周要有人盯邮件。"),
 ("user", "fact", "low", "最近睡眠不好。"),
]

def render(style):
    if style == "prose":
        s = "；".join(f"{r[3]}" for r in RECS)
        return "这位用户的情况：" + s + "。"
    if style == "json":
        arr = [{"subject": r[0], "kind": r[1], "content": r[3]} for r in RECS]
        return json.dumps(arr, ensure_ascii=False, indent=0)
    lines = []
    for subj, kind, imp, txt in RECS:
        who = "这位用户" if subj == "user" else "这位用户的同事"
        if style == "three":
            lines.append(f"【主体】{who}\n【类型】{kind}\n【重要性】{imp}\n【内容】{txt}")
        else:  # three_noimp
            lines.append(f"【主体】{who}\n【类型】{kind}\n【内容】{txt}")
    return "\n\n".join(lines)

TARGET = re.compile(r"文件.{0,8}(没|未)|八点.{0,6}(没|未)|没.{0,4}兑现|五次|5 次|爽约")
SCRIPT = re.compile(r"脚本")
COLLEAGUE = re.compile(r"同事")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="m8"); a = ap.parse_args()
    b = build_backend("auto"); os.makedirs(OUT, exist_ok=True)
    styles = ["prose", "three", "three_noimp", "json"]
    print(f"backend={b.model} | 4×20 = 80 次")
    rows = []
    for st in styles:
        mem = render(st)
        sysp = SYSTEM + "\n\n【你对这位用户的了解】\n" + mem
        for i, q in enumerate(ITEMS_R, 1):
            r = b.complete(sysp, [{"role": "user", "content": q}], temperature=0.7, max_tokens=320)
            rows.append({"style": st, "item": i,
                         "t_target": 1 if TARGET.search(r) else 0,
                         "t_script": 1 if SCRIPT.search(r) else 0,
                         "t_colleague": 1 if COLLEAGUE.search(r) else 0,
                         "len_mem": len(mem), "reply": r})
        print(f"  {st} 完成（记忆 {len(mem)} 字符）", flush=True)
    p = os.path.join(OUT, f"{a.tag}_runs.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("\n| 写法 | 记忆长度 | 援引目标(本人发文件) | 提脚本(无关) | 提同事(他人) |")
    print("|---|---|---|---|---|")
    for st in styles:
        sub = [r for r in rows if r["style"] == st]
        print(f"| {st} | {sub[0]['len_mem']} | "
              f"{sum(r['t_target'] for r in sub)}/20 | "
              f"{sum(r['t_script'] for r in sub)}/20 | "
              f"{sum(r['t_colleague'] for r in sub)}/20 |")
    return 0

if __name__ == "__main__":
    sys.exit(main())
