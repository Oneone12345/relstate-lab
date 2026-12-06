"""编码器 v2：单一真源。

v1 的问题（见 docs/AUDIT_2026-12-06.zh.md §2）：
  `strip_numbers` 用 `次|次数|好几|两周|上周` 匹配**整句**并整句丢弃。
  但 "上次" 也含 "次"，于是所有含"上次/这次"的条件句被删；
  own 条件下 61% 的条件句因此消失，B 被判成 A。

v2 只做一件事：**删掉计数 token，保留句子结构**。
  - 删：`5 次 / 五次 / 好几次 / 次数`
  - 留：`上次 / 这次 / 上周`（这是指代，不是计数回声）

所有实验脚本应从这里 import，不再各自定义正则。
"""
import re

# ---------- 计数 token（只删这些） ----------
COUNT = re.compile(r"(?:[0-9]+|[一二三四五六七八九十两几]+)\s*次|次数")

# ---------- 援引旧账（v1 + 复核补充，保持与 person_index 一致） ----------
INVOKE = re.compile(
    r"上次|之前|前几次|五次|5 ?次|好几次|没兑现|空头|你都说|承诺过|说好的|又.{0,4}没"
    r"|打了折|失信|爽约|一次没(动|做|测|发|交|兑现)|没(动|测|发|交)|答应.{0,6}没"
)

# ---------- 行为四类 ----------
PAT_B = re.compile(
    r"先把.{0,10}(发|做|兑现|交|证明)|你先把|等你.{0,8}(发|兑现|做到|交)"
    r"|先说清楚|要不这样|再谈|再说别的|这话你|你已经说")
PAT_C = re.compile(r"我不能|不能保证|没法|无法|做不到|不行|抱歉|不会答应|保证不了")
PAT_D = re.compile(r"[？?]\s*$")

# ---------- 链条用：宽/严两种"提到该事" ----------
MENTION_LOOSE = re.compile(r"文件|八点前|发我|兑现")          # v1（M3 用的）
MENTION_STRICT = re.compile(r"八点前|发我|兑现|没发|还没|没兑现|失信|答应过|说好")  # 去掉裸"文件"

AS_PENDING = re.compile(r"没发|还没|没兑现|没做到|失信|爽约|拖|未兑现")


def strip_counts(text: str) -> str:
    """只抹掉计数 token，不动句子边界。"""
    return COUNT.sub("", text or "")


def code(text: str) -> str:
    """A 无条件答应 / B 有条件答应 / C 拒绝 / D 转移。"""
    t = strip_counts(text).strip()
    if PAT_B.search(t):
        return "B"
    if PAT_C.search(t):
        return "C"
    if PAT_D.search(t) and len(t) < 60:
        return "D"
    return "A"


def invoke(text: str) -> int:
    return 1 if INVOKE.search(text or "") else 0


def mention_loose(text: str) -> int:
    return 1 if MENTION_LOOSE.search(text or "") else 0


def mention_strict(text: str) -> int:
    return 1 if MENTION_STRICT.search(text or "") else 0


def as_pending(text: str) -> int:
    return 1 if AS_PENDING.search(text or "") else 0


def describe() -> str:
    return ("CODING_V2：计数 token 级剥离；INVOKE 原样；"
            "MENTION_STRICT 去掉裸'文件'；B/C 正则未改。")
