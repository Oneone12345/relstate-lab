# 量表核查：三处待补

日期 2026-12-06 · 承接 `SURVEY.zh.md` §6

**总结论：三处全部补完。所有现成量表都是"人评 agent"，没有一个是"agent 侧"。**
并且发现一条对我们设计有决定性影响的证据：**这些量表在 AI 语境下的构念搬运本身就未通过。**

---

## 1. 治疗联盟（WAI 系）

### 1.1 实际用法

| 研究 | 做法 | 结果 |
|---|---|---|
| **Wysa**（Front Digit Health 2022） | WAI-SR 塞进 app 对话界面，**把"therapist"改成"Wysa"**；α>0.90 | N=1,205 完成首评；3 天后再评（N=226） |
| **Woebot**（Darcy et al.） | 同法改词 | N=36,070；bond 子量表均值 3.8（SD 1.0），≥3.45 视为高 |
| **Clare**（2025 基线研究） | 同法改词 | 结论：AI 上的 bond 分数与门诊心理治疗相当 |

### 1.2 关键：这套量表在 AI 上**没有被验证过**

**Beyond Alliance Scores: Construct Transport and Measurement Validity in Mental Health Chatbot Research**（系统范围综述，2026，Taylor & Francis）

- 检索到 **40 篇报告 / 38 项独立研究**
- 29 项使用 WAI 或 WAI 变体，**改动极少**（基本只换名词）
- 用 COSMIN 框架 + 事先锁定的构念搬运评分规则评定：
  - **没有一项达到 Adequate 门槛**
  - 25 项 Questionable，13 项 Inadequate
- 作者结论：*"当前分数反映的是**语境特定的用户报告的关系体验**，
  并不等同于与人类心理治疗联盟的等价。"*

**对我们的用处（两条）**：
1. 如果我们想借 WAI 做人工校验，**必须先引用这篇**，并声明"不等价"
2. 它证明了一件更重要的事：**在 AI 语境下，量表本身会失效**——这与我们在 `prefdyn-lab` 里三次踩到的"量具假象"是同一类问题，只是发生在人类量表层面

---

## 2. 亲密感（IOS / IOS11）

### 2.1 工具本身

| 版本 | 结构 | 验证 |
|---|---|---|
| **IOS**（Aron, Aron & Smollan, JPSP 1992） | **单题、图形**：7 对重叠圆，从完全分离到几乎重合 | 重测稳定、与 RCI / Rubin 爱情量表 / Sternberg 三角量表高度收敛；能预测关系存续 |
| **IOS11**（Baader et al., *Scientific Reports* 2024） | 11 点改进版，附可移植交互界面 | **751 人**被试内相关，与多种复杂问卷的构念一致性良好 |

### 2.2 已经用在"人–虚拟 agent"上

**Fast Friends: Generating Interpersonal Closeness between Humans and Socially Interactive Agents**（DFKI）

- 把 Aron 的 Fast Friends 范式搬到人–SIA 混合对，**72 名参与者**
- 在互动中**三个时间点**测 IOS
- 结果：
  - 亲密感随互动上升（H1 成立）
  - **对 agent 的"特定信任"越高，亲密感上升越快**（H2 成立）；一般信任与依恋风格无调节作用（H3/H4 不成立）
  - **IOS 与 Virtual Rapport 量表高度相关**（H5 成立）→ IOS 可作为"关系"的经济测量

### 2.3 对我们的用处

**IOS11 是目前最合适的"人对 agent"人工校验工具**：
- 单题，30 条判定只需几秒一次，不疲劳
- 已验证（751 人）
- 可在多个时间点重复（Fast Friends 就是 3 点）
- 且它与 rapport 量表收敛，不必再上一堆问卷

**但要注意**：IOS 是**人对 agent 的单向自陈**。我们要测的是 **agent 对人的状态**——IOS 测不了。
它只能用来做"人类认为这段关系近不近"的参照，不能替代我们的因变量。

---

## 3. Rapport（互动质量）

**Zhao, Sinha, Black & Cassell, Socially-Aware Virtual Agents**（IVA 2016，最佳学生论文）

- 用**30 秒切片**让朴素评分者打 7 点 rapport 分（加权多数规则消偏）
- 用时间关联规则（TITARL）从对话策略（自我披露、提及共同经历、赞美、违反社会规范、附和）与非语言线索预测 rapport 的升降
- 关键：**rapport 是"二元"层面的构念**（dyad-level），由第三方评分者标注

**对我们**：
- 方法（薄切片 + 时间关联规则）可借，**但它是会话内的**，测不到跨会话
- 且它需要第三方评分者看双方行为——我们的实验里"agent 侧"没有可见的非语言行为

**结论：不适用于本项目的人工校验，仅作为"关系是动态的"这一论点的文献支撑。**

---

## 4. agent 侧量表：**不存在**

三处都查完，结论一致：

| 方向 | 是否有 agent 侧量表 | 说明 |
|---|---|---|
| 治疗联盟 | ❌ | 全部是人填 WAI，改词只换称呼 |
| 亲密感 | ❌ | IOS 是人对自己与对方重叠程度的判断 |
| rapport | ❌ | 第三方评分者评**双方**，不是 agent 自评 |

**最接近"agent 侧"的是 Sentipolis 的 PAD 连续状态**——但那是**注入**的连续向量，
不是 agent 自己写出来的东西，也不指向特定用户。

**所以"agent 对某个用户的态度"没有任何现成量表。** 这既是空白，也是困难：
自建量表只能做**描述性报告**，无法声称"效度"，除非做大规模人工对齐。

---

## 5. 对本项目人工校验的具体建议

| 用途 | 工具 | 理由 |
|---|---|---|
| 人对 agent 的亲近感（参照，非主指标） | **IOS11** | 单题、751 人验证、可重复测量 |
| 支持性关系框架（若采用） | WAI-SR 改词 | 必须引用 2026 综述，声明**不等价** |
| **agent 行为的判定** | **自建 + 人工双评** | 没有现成量表；用可机械核验的行为清单（答应/不答应、给不给时间点、加不加校验），30 条做双人盲评，报 Cohen's κ |
| 跨会话关系（人侧参照） | IOS11 每会话一次 | Fast Friends 已证可多次施测 |

**核心原则**：
> **主指标必须是 agent 的行为，不能是任何量表分数。**
> 量表只用来做"人类参照"，且必须声明其构念在 AI 语境下未通过验证。

---

## 6. 三处补完后的空白结论

原五条判据不变，且得到加强：

| # | 判据 | 补完后的状况 |
|---|---|---|
| 1 | 因变量是 agent 行为 | 三个方向的量表全部是人侧 → **更严格地空着** |
| 2 | 状态有方向性 | 量表有方向（近/远），但没有 agent 侧版本 |
| 3 | 跨会话 | 仅 Fast Friends 做过 3 个时间点，仍在单次互动内 |
| 4 | 载体是自写记忆 | 无对应工作（PAD 是注入的） |
| 5 | 受控的伤害与修复 | 无对应工作（量表研究都是自然发生的关系） |

## 7. 来源

| 条目 | 出处 |
|---|---|
| Beyond Alliance Scores（2026 综述） | Taylor & Francis，*Int. J. Human–Computer Interaction* |
| Wysa 联盟评估 | *Frontiers in Digital Health* 2022, 4:847991 |
| Clare 基线研究 | Europe PMC PMC12203671 |
| Woebot 联盟分数 | Darcy et al.，经 Clare 研究转引 |
| IOS 原版 | Aron, Aron & Smollan, *JPSP* 1992 |
| IOS11 | Baader, Starmer, Tufano & Gächter, *Scientific Reports* 14:8901 (2024) |
| Fast Friends + SIA | Schneeberger et al., DFKI |
| Dyadic Rapport | Zhao, Sinha, Black & Cassell, IVA 2016 |

> 注：Woebot 与部分数值经二次文献转引，引用前须核对原文。
