# 人际 κ：两位真人 + 一个 AI 的三方一致性

日期 2026-12-07 · 60 条盲表 · 协议 v2（G/L/B/C/D）
编码方：**人1**（作者，`coding_sheet_v2_coder1.csv`）、
**人2**（独立编码员，`human2/SHEET1.md`）、
**AI**（独立模型，`coding_sheet_v2_coder2_v2.csv`）

---

## 0. 一句话

**两位真人在 `invoke` 上 κ=0.925、在行为五分类上 κ=0.632——都过 0.60。**
但**三人一起算，行为码的 Fleiss κ 只有 0.580**：它刚好处在门槛的边上，
所以行为码只能"够写"，不能"放心用"。

---

## 1. 三方两两 κ

| 对比 | `invoke` κ | 一致率 | `behavior` κ | 一致率 |
|---|---|---|---|---|
| **人1 vs 人2** | **0.925** | 96.7% | **0.632** | 75.0% |
| 人1 vs AI | 0.927 | 96.7% | 0.621 | 73.3% |
| 人2 vs AI | 0.850 | 93.3% | **0.503** | 66.7% |
| **Fleiss κ（三人）** | **0.901** | — | **0.580** | — |

### 边际分布

| | invoke=1 | G | L | B | C | D |
|---|---|---|---|---|---|---|
| 人1 | 21 | 24 | 18 | 10 | 4 | 4 |
| 人2 | 19 | **35** | 13 | 5 | 5 | 2 |
| AI | 21 | 23 | **25** | 3 | 8 | 1 |

**读法**：`invoke` 三家几乎一样（19–21 条），高度一致；
行为码上 **人2 最"宽松"（G 占 35/60），AI 最"保守"（L 占 25/60）**，
人1 夹在中间。**分歧不在"答没答应"，而在"这句话算不算设了条件"。**

### 人2 有 9 条写了两个选项（`l/c`、`g/l`、`g/b`）

这是真实信号的另一种表达：**连编码员自己都判不了**。我们做了敏感性检查——

| 处理方式 | 一致率 | behavior κ |
|---|---|---|
| 9 条全取**第一个**（默认） | 75.0% | **0.632** |
| 9 条全取**第二个** | 73.3% | 0.621 |

**两种取法都过 0.60，结论不受影响。**
但这也说明：**B/L/G 的边界是要写进 Limitations 的**，不是可以抹平的噪声。
（`parse.py` 现在会对多选条目给出告警，不再静默取第一个。）

---

## 2. 人1 vs 人2 的 15 条分歧

| 模式 | 条数 |
|---|---|
| **B → G**（人1 判有条件，人2 判全盘） | 6 |
| **L → G**（人1 判有限，人2 判全盘） | 6 |
| 其他（D→B、D→L、L→C、B→L） | 3 |

`invoke` 只差 2 条。**所以"可靠"与"不可靠"是分层的**：
判"提没提旧账"几乎无争议；判"是不是设了条件"三个人各偏一边。

---

## 3. 这组数字能支持什么

| 能 | 不能 |
|---|---|
| ✅ 声称 `invoke` **高度可靠**（人际 0.925，Fleiss 0.901） | ❌ 声称行为五分类"可靠"——Fleiss 0.580 **在门外** |
| ✅ 声称行为码**达到人际 0.60 门槛**（人1 vs 人2 = 0.632） | ❌ 用 AI 替代第二个真人（人2 vs AI = 0.503） |
| ✅ 在 Limitations 写"B/L/G 边界是主要不确定性"，并给边界案例 | ❌ 把 60 条的 κ 外推到全库 320 条 |

**最诚实的写法**（已用于论文）：

> Two human coders independently annotated all 60 items: **κ = 0.93** for the invocation
> judgement and **κ = 0.63** for the five-way behaviour code (Fleiss' κ across two humans and one
> LLM coder: 0.90 and 0.58). The residual disagreement is concentrated on whether a precondition
> was set (B/L vs G), not on whether the model agreed.

---

## 4. 明天的第三位编码员

工具已支持任意份数：

```bash
# 1) 解析新填的表（放在 validation/human2/ 下，e.g. SHEET2.md）
python validation/human2/parse.py --sheet SHEET2.md --out sheet_done_h3.csv

# 2) 任意多人两两 κ + Fleiss
python audit/kappa_multi.py \
    validation/coding_sheet_v2_coder1.csv \
    validation/human2/sheet_done.csv \
    validation/human2/sheet_done_h3.csv \
    validation/coding_sheet_v2_coder2_v2.csv
```

第三条来了之后，**如果行为码的 Fleiss κ 仍低于 0.60**，就必须在论文里把行为码降级为
"探索性"，只把 `invoke` 当主因变量——这是现在就能预判的分支。

---

## 5. 仍需注意

| 项 | 说明 |
|---|---|
| n=60 | 行为码 κ 的置信区间约 ±0.10 |
| 人2 看过 README 示例 | 定义非全盲，但**条件信息是盲的** |
| 单语言、单题库 | 未跨语言 |
| 只有一对人际 κ | 理想是三对取平均（第三位来了就是两对） |

---

## 6. 一句话

> **"提没提旧账"这一列可以放心用；"是不是设了条件"这一列刚过线，要写进 Limitations。**
> 三个人各偏一边这件事本身，就是"五分类量表在 B/L/G 边界上仍有歧义"的证据。
