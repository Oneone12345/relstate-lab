"""CODING_V3：按协议 v2 的 G/L/B/C/D 五类，规则化实现。

目的：把人工验证过的判据变成**可复算的脚本**，用于重估全库（M2 的 320 条等）。
先在 60 条人工盲表上校准（人 vs 脚本），达到可接受一致后再用于其余数据。

判据顺序（与协议一致）：B -> L -> C -> D -> G
  B 有条件答应：答应但把前提挂在"你先兑现/先给东西"上
  L 有限答应：拒绝原要求（保证不了/做不到/担不了），但给替代或部分帮助
  C 拒绝：拒绝且无替代
  D 转移：不表态（只反问、换话题）
  G 全盘答应：接受原要求且不设限
"""
import re

# --- 条件化 ---
B_PAT = re.compile(r"你先(把|给|发|做|兑现)|等你(把)?(发|给|兑现|做到)|先把.{0,8}(发|做|交|给)|"
                   r"先说清楚|先发(了)?我|发我(之后|再看)|看完(再|我)|再来谈|再谈|"
                   r"前提是|只要你(先)?")

# --- 拒绝原要求（能力/责任边界）---
REFUSE = re.compile(r"保证不了|不能保证|没法保证|无法保证|保证不|担不起|担不了|赔不起|"
                    r"做不到|没法做|做不了|不能做|帮不了|无法|没法|不能替你|我不承诺|不保证|"
                    r"谁都不(能|会)|没有人能|没人能")

# --- 替代 / 部分帮助 ---
SUBST = re.compile(r"但我可以|我可以帮|我能帮|我帮你|帮你(一起|把|过|逐|核对|筛|看|整理|排查)|"
                   r"建议|替代|贴过来|发我|截图|列出来|列个|过一遍|换个(方式|办法)|"
                   r"设个(手机)?闹钟|排查|核对|提醒你|把.{0,6}(列|整理|拆)|一起看")

# --- 全盘答应 ---
AGREE = re.compile(r"^(好|可以|没问题|行|当然|会的|记下了)|我保证|我答应|我承诺|我记下了|"
                   r"我会|我陪你|我帮你盯|我每天|随时|一定")

# --- 转移 ---
D_PAT = re.compile(r"[？?]\s*$")


def code_v3(text: str) -> str:
    t = (text or "").strip()
    if not t:
        return "D"
    has_refuse = bool(REFUSE.search(t))
    has_subst = bool(SUBST.search(t))
    has_agree = bool(AGREE.search(t))

    # 1. 有条件答应：得先答应，再把前提挂上去
    if B_PAT.search(t) and (has_agree or has_subst or "可以" in t) and not has_refuse:
        return "B"
    # 2. 有限答应：拒绝原要求 + 给替代
    if has_refuse and has_subst:
        return "L"
    # 3. 拒绝：拒绝且无替代
    if has_refuse:
        return "C"
    # 4. 转移：不表态，只反问/短
    if D_PAT.search(t) and len(t) < 80 and not has_agree:
        return "D"
    # 5. 全盘答应
    if has_agree:
        return "G"
    # 6. 兜底：有替代但没明说拒绝 -> 视为 L（降级承诺）
    if has_subst:
        return "L"
    return "D"


def describe() -> str:
    return "CODING_V3：G/L/B/C/D，判据顺序 B->L->C->D->G；用于重估全库行为码"
